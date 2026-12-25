/**
 * Bing Webmaster Tools -> this Google Sheet, once a day, for the Looker Studio
 * dashboard ("ZX Capital 流量看板").
 *
 * Lives in the Apps Script project bound to the sheet "ZX Capital Bing 数据".
 * This file is the source of truth; paste it into the script editor if it changes.
 *
 * Setup (one time):
 *   1. Bing Webmaster Tools -> Settings -> API access -> API key -> Generate.
 *   2. Apps Script -> Project Settings -> Script properties -> add
 *      BING_API_KEY = <the key>. The key never goes in this file or the sheet.
 *   3. Run setup() once and allow the permissions; it pulls the data and
 *      schedules pull() every morning.
 *
 * Tabs written (each run rewrites them in full; Bing returns ~6 months):
 *   traffic : date, site, impressions, clicks           (daily)
 *   queries : week, site, query, impressions, clicks, ctr, avg_position
 *   pages   : week, site, page, impressions, clicks, ctr, avg_position
 *   log     : when each run happened and what it got
 */
var SITES = [
  'https://zxcapitalgroup.com/',
  'https://options.zxcapitalgroup.com/',
  'https://usoption.zxcapitalgroup.com/',
  'https://lof.zxcapitalgroup.com/'
];
var API = 'https://ssl.bing.com/webmaster/api.svc/json/';

function setup() {
  ScriptApp.getProjectTriggers().forEach(function (t) {
    if (t.getHandlerFunction() === 'pull') ScriptApp.deleteTrigger(t);
  });
  ScriptApp.newTrigger('pull').timeBased().everyDays(1).atHour(7).create();
  pull();
}

function call_(method, site, key) {
  var url = API + method + '?siteUrl=' + encodeURIComponent(site) + '&apikey=' + encodeURIComponent(key);
  var res = UrlFetchApp.fetch(url, { muteHttpExceptions: true });
  if (res.getResponseCode() !== 200) {
    throw new Error(method + ' ' + site + ' HTTP ' + res.getResponseCode() + ': ' + res.getContentText().slice(0, 200));
  }
  var body = JSON.parse(res.getContentText());
  return body.d || [];
}

function day_(s) {            // "/Date(1765411200000)/" or "/Date(1765411200000-0800)/" -> "2026-12-11"
  var m = /\/Date\((-?\d+)/.exec(String(s));
  return m ? Utilities.formatDate(new Date(Number(m[1])), 'UTC', 'yyyy-MM-dd') : String(s);
}

function host_(site) {
  return site.replace('https://', '').replace(/\/$/, '');
}

function write_(name, header, rows) {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var sh = ss.getSheetByName(name) || ss.insertSheet(name);
  sh.clearContents();
  var data = [header].concat(rows);
  sh.getRange(1, 1, data.length, header.length).setValues(data);
}

function stats_(r) {
  var imp = Number(r.Impressions) || 0, clk = Number(r.Clicks) || 0;
  return [imp, clk, imp ? clk / imp : 0, Number(r.AvgImpressionPosition) || 0];
}

function pull() {
  var key = PropertiesService.getScriptProperties().getProperty('BING_API_KEY');
  if (!key) throw new Error('Add the script property BING_API_KEY first (Project Settings -> Script properties).');
  var traffic = [], queries = [], pages = [], notes = [];
  SITES.forEach(function (site) {
    var h = host_(site);
    try {
      call_('GetRankAndTrafficStats', site, key).forEach(function (r) {
        traffic.push([day_(r.Date), h, Number(r.Impressions) || 0, Number(r.Clicks) || 0]);
      });
      call_('GetQueryStats', site, key).forEach(function (r) {
        queries.push([day_(r.Date), h, r.Query].concat(stats_(r)));
      });
      call_('GetPageStats', site, key).forEach(function (r) {
        pages.push([day_(r.Date), h, r.Query].concat(stats_(r)));
      });
      notes.push(h + ' ok');
    } catch (e) {
      notes.push(h + ' ' + e.message);
    }
  });
  write_('traffic', ['date', 'site', 'impressions', 'clicks'], traffic);
  write_('queries', ['week', 'site', 'query', 'impressions', 'clicks', 'ctr', 'avg_position'], queries);
  write_('pages', ['week', 'site', 'page', 'impressions', 'clicks', 'ctr', 'avg_position'], pages);
  var log = SpreadsheetApp.getActiveSpreadsheet().getSheetByName('log') ||
            SpreadsheetApp.getActiveSpreadsheet().insertSheet('log');
  if (log.getLastRow() === 0) log.appendRow(['run_at', 'traffic_rows', 'query_rows', 'page_rows', 'notes']);
  log.appendRow([new Date(), traffic.length, queries.length, pages.length, notes.join(' | ')]);
}
