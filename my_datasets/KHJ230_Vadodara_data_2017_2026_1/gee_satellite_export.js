// Google Earth Engine script: daily Vadodara satellite layers, 2017 to now.
// Paste into https://code.earthengine.google.com (needs a free GEE account), press Run,
// then start each export from the Tasks tab. Files land in your Google Drive (folder KHJ230).

var city = ee.Geometry.Rectangle([73.05, 22.15, 73.32, 22.45]);   // same box as the daily table
var start = '2017-01-01', end = '2026-12-13';

function dailyMean(col, band, scale, name) {
  var days = ee.List.sequence(0, ee.Date(end).difference(ee.Date(start), 'day').subtract(1));
  var fc = ee.FeatureCollection(days.map(function (d) {
    var d0 = ee.Date(start).advance(d, 'day');
    var img = col.filterDate(d0, d0.advance(1, 'day')).select(band).mean();
    var v = img.reduceRegion({reducer: ee.Reducer.mean(), geometry: city, scale: scale, maxPixels: 1e9}).get(band);
    return ee.Feature(null, {date: d0.format('YYYY-MM-dd'), value: v});
  }));
  Export.table.toDrive({collection: fc, description: name, folder: 'KHJ230', fileFormat: 'CSV'});
}

// NO2 column (traffic + industry), Sentinel-5P, from July 2018
dailyMean(ee.ImageCollection('COPERNICUS/S5P/OFFL/L3_NO2'), 'tropospheric_NO2_column_number_density', 1113, 's5p_no2_daily');
// SO2 column (industry), Sentinel-5P, from Dec 2018
dailyMean(ee.ImageCollection('COPERNICUS/S5P/OFFL/L3_SO2'), 'SO2_column_number_density', 1113, 's5p_so2_daily');
// CO column, Sentinel-5P, from July 2018
dailyMean(ee.ImageCollection('COPERNICUS/S5P/OFFL/L3_CO'), 'CO_column_number_density', 1113, 's5p_co_daily');
// Aerosol optical depth at 1 km, MODIS MAIAC (scaled by 0.001)
dailyMean(ee.ImageCollection('MODIS/061/MCD19A2_GRANULES'), 'Optical_Depth_055', 1000, 'modis_maiac_aod_daily');

// Yearly land cover shares (Dynamic World, 10 m, from mid-2015)
var classes = ['water','trees','grass','flooded_vegetation','crops','shrub_and_scrub','built','bare','snow_and_ice'];
var years = ee.List.sequence(2017, 2026);
var lc = ee.FeatureCollection(years.map(function (y) {
  var img = ee.ImageCollection('GOOGLE/DYNAMICWORLD/V1').filterBounds(city)
    .filterDate(ee.Date.fromYMD(y, 1, 1), ee.Date.fromYMD(y, 12, 31)).select('label').mode();
  var hist = ee.Dictionary(img.reduceRegion({reducer: ee.Reducer.frequencyHistogram(), geometry: city, scale: 10, maxPixels: 1e10}).get('label'));
  return ee.Feature(null, {year: y, histogram: hist});
}));
Export.table.toDrive({collection: lc, description: 'dynamic_world_yearly', folder: 'KHJ230', fileFormat: 'CSV'});
