import json, re, sys, pandas as pd
out = sys.argv[-1]; rows = []
for src in sys.argv[1:-1]:
    t = json.load(open(src))[0]['text']
    body = t.split('BEGIN\n', 1)[1].split('\nEND', 1)[0]
    rows += [l.split(' ~~ ') for l in body.split('\n') if l.strip() and ' ~~ ' in l and not l.startswith('[output truncated')]
df = pd.DataFrame([r for r in rows if len(r)==6], columns=['tender_id', 'ifb_notice_no', 'title', 'location', 'department', 'sub_department'])
df['tender_id'] = df.tender_id.astype(int)
df = df.drop_duplicates('tender_id').sort_values('tender_id', ascending=False)
print('bad rows:', sum(len(r)!=6 for r in rows))
T = df.title.str.upper()
def fy(s):
    m = re.search(r'(20\d\d)\s*[-–‐/]\s*(\d{2,4})', s)
    if m: return f"{m.group(1)}-{m.group(2)[-2:]}"
    m = re.search(r'(?<!\d)(2[2-7])\s*[-–‐]\s*(2[3-8])(?!\d)', s)
    return f"20{m.group(1)}-{m.group(2)}" if m and int(m.group(2)) == int(m.group(1)) + 1 else ''
df['financial_year'] = [fy(a) or fy(b) for a, b in zip(df.ifb_notice_no, df.title)]
def wards(s):
    out = set()
    for m in re.finditer(r'(?:WARD|\bW)\s*(?:NO\.?|NUMBER)?\s*[-:.]?\s*((?:\d{1,2}\s*(?:,|&|AND|TO|/)\s*)*\d{1,2})', s):
        for n in re.findall(r'\d{1,2}', m.group(1)): out.add(int(n))
    return ';'.join(str(x) for x in sorted(out))
df['wards'] = T.map(wards)
df['zones'] = T.map(lambda s: ';'.join(z.title() for z in ['NORTH', 'SOUTH', 'EAST', 'WEST'] if re.search(rf'\b{z}\s*-?\s*ZONE|\b{z}ZONE|ZONE\s*-?\s*{z}', s) or re.search(rf'\b{z[0]}Z\b', s)))
cats = [('solid_waste', r'SOLID WASTE|GARBAGE|SWM|MSW|DUMP|WASTE COLLECTION|SWEEP|LANDFILL|TRANSFER STATION|SBM|TOILET'),
        ('drainage', r'DRAIN|SEWER|STORM|STP|SEWAGE|GUTTER|PUMPING STATION'),
        ('water', r'WATER|PIPE ?LINE|TANK|BOREWELL|TUBEWELL|RECHARGE'),
        ('road', r'ROADS|CARPET|PILI MATI|MURAM|STONE DUST|PAVER FINISHER|ROAD CONSULT|PAVER|FOOTPATH|BRIDGE|FLYOVER|RESURFAC|ASPHALT|BLACK TOP|PATCH'),
        ('street_light', r'STREET ?LIGHT|\bLED\b|LIGHTING|TRAFFIC SIGNAL'),
        ('garden', r'GARDEN|PARKS|TREE|PLANTATION|LAKE|HORTICULT|ZOO|SAYAJI BAUG'),
        ('building', r'BUILDING|CONSTRUCTION OF|HALL|SCHOOL|HOSPITAL|OFFICE|QUARTER|AWAS|HOUSING|CIVIL WORK')]
df['category'] = T.map(lambda s: next((c for c, p in cats if re.search(p, s)), 'other'))
sd = df.sub_department.str.upper()
df.loc[sd.str.contains('SOLID WASTE'), 'category'] = 'solid_waste'
df.loc[sd.str.contains('STREET LIGHT') & (df.category == 'other'), 'category'] = 'street_light'
df.loc[sd.str.contains('ROAD PROJECT') & (df.category == 'other'), 'category'] = 'road'
area_kw = r'(?:AT|NEAR|OF|IN|FROM|TO)\s+([A-Z][A-Z .]{2,40}?)\s+(?:ROAD|AREA|LAKE|GARDEN|CHAR RASTA|CIRCLE|GAM|VILLAGE|NAGAR|SOCIETY|TALAV)'
df['places_mentioned'] = T.map(lambda s: '; '.join(dict.fromkeys(m.strip() for m in re.findall(area_kw, s)))[:200])
df['has_gujarati'] = df.title.str.contains(r'[઀-૿]').astype(int)
df.to_csv(out + '/vmc_awarded_tenders.csv', index=False)
lines = [f'VMC awarded tenders on nProcure: {len(df)} rows (tender IDs {df.tender_id.min()}–{df.tender_id.max()})',
         'Note: the public list has no award date, value or bidder; year comes from the IFB/title (financial year).', '',
         'By financial year:', df.financial_year.replace('', 'unknown').value_counts().sort_index().to_string(), '',
         'By category:', df.category.value_counts().to_string(), '',
         'By sub-department:', df.sub_department.value_counts().head(15).to_string(), '',
         f"Ward parsed: {(df.wards != '').sum()}  Zone parsed: {(df.zones != '').sum()}  Either: {((df.wards != '') | (df.zones != '')).sum()}", '',
         'By zone:', df.zones.replace('', 'none').value_counts().to_string(), '',
         'By ward (count of tenders naming each ward):',
         pd.Series([w for s in df.wards for w in s.split(';') if w]).astype(int).value_counts().sort_index().to_string(),
         '', f"Titles with Gujarati text: {df.has_gujarati.sum()}"]
open(out + '/vmc_tenders_summary.txt', 'w').write('\n'.join(lines))
print('\n'.join(lines))
