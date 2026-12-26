/**
 * Rojmel Multi-Account Google Apps Script
 * Paste into Extensions -> Apps Script inside "Rojmel Daily Expenses" Sheet.
 * After pasting: Deploy -> Manage deployments -> Edit -> Version: New version -> Deploy.
 */

const DEFAULT_SHEET_NAME = "Sheet1";
const HEADERS = ["Date", "Type", "Detail", "Amount", "Timestamp"];

function sanitizeSheetName(raw) {
  var name = String(raw || "").trim();
  if (!name || name.toLowerCase() === "default" || name.toLowerCase() === "sheet1" || name.toLowerCase() === "cash book") {
    return DEFAULT_SHEET_NAME;
  }
  name = name.replace(/[:\\/?*\[\]]/g, " ").replace(/\s+/g, " ").trim();
  if (!name) return DEFAULT_SHEET_NAME;
  if (name.length > 95) name = name.slice(0, 95).trim();
  return name;
}

function getSpreadsheet() {
  return SpreadsheetApp.getActiveSpreadsheet();
}

function getOrCreateSheet(rawName) {
  var ss = getSpreadsheet();
  var name = sanitizeSheetName(rawName);
  var sheet = ss.getSheetByName(name);
  if (!sheet) {
    sheet = ss.insertSheet(name);
    sheet.getRange(1, 1, 1, HEADERS.length).setValues([HEADERS]);
    sheet.getRange(1, 1, 1, HEADERS.length).setFontWeight("bold");
  } else if (sheet.getLastRow() === 0) {
    sheet.getRange(1, 1, 1, HEADERS.length).setValues([HEADERS]);
    sheet.getRange(1, 1, 1, HEADERS.length).setFontWeight("bold");
  }
  return sheet;
}

function formatDateCell(val, tz) {
  if (!val) return "";
  if (val instanceof Date) {
    return Utilities.formatDate(val, tz, "yyyy-MM-dd");
  }
  var s = String(val).trim();
  if (/^\d{4}-\d{2}-\d{2}/.test(s)) return s.slice(0, 10);
  var d = new Date(s);
  if (!isNaN(d.getTime())) {
    return Utilities.formatDate(d, tz, "yyyy-MM-dd");
  }
  return s;
}

function normalizeRow(row, tz) {
  return {
    date: formatDateCell(row[0], tz),
    type: String(row[1] || "").trim(),
    detail: String(row[2] || "").trim(),
    amount: Number(row[3] || 0)
  };
}

function entriesMatch(rowObj, target) {
  if (!target) return false;
  var tDate = String(target.date || "").trim().slice(0, 10);
  var tType = String(target.type || "").trim();
  var tDetail = String(target.detail || "").trim();
  var tAmount = Number(target.amount || 0);
  return (
    rowObj.date === tDate &&
    rowObj.type === tType &&
    rowObj.detail === tDetail &&
    Math.abs(rowObj.amount - tAmount) < 0.001
  );
}

function jsonOut(obj) {
  return ContentService
    .createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}

function doGet(e) {
  try {
    var params = (e && e.parameter) ? e.parameter : {};
    var action = String(params.action || "list").toLowerCase();
    var ss = getSpreadsheet();
    var tz = ss.getSpreadsheetTimeZone() || "Asia/Kolkata";

    if (action === "books") {
      var names = ss.getSheets().map(function(s) { return s.getName(); });
      return jsonOut({ ok: true, books: names });
    }

    var sheetName = sanitizeSheetName(params.sheet || DEFAULT_SHEET_NAME);
    var sheet = ss.getSheetByName(sheetName);
    if (!sheet) {
      return jsonOut({ ok: true, sheet: sheetName, entries: [] });
    }

    var lastRow = sheet.getLastRow();
    if (lastRow < 2) {
      return jsonOut({ ok: true, sheet: sheetName, entries: [] });
    }

    var values = sheet.getRange(2, 1, lastRow - 1, 5).getValues();
    var entries = [];
    for (var i = 0; i < values.length; i++) {
      var row = values[i];
      if (!row[0] && !row[2] && !row[3]) continue;
      var ts = row[4];
      var tsStr = ts instanceof Date ? ts.toISOString() : String(ts || "");
      entries.push({
        id: i + 1,
        date: formatDateCell(row[0], tz),
        type: String(row[1] || "+").trim(),
        detail: String(row[2] || "").trim(),
        amount: Number(row[3] || 0),
        timestamp: tsStr
      });
    }

    return jsonOut({ ok: true, sheet: sheetName, entries: entries });
  } catch (err) {
    return jsonOut({ ok: false, error: String(err) });
  }
}

function doPost(e) {
  try {
    var raw = (e && e.postData && e.postData.contents) ? e.postData.contents : "{}";
    var data = JSON.parse(raw);
    var action = String(data.action || "add").toLowerCase();
    var sheetName = sanitizeSheetName(data.sheet || DEFAULT_SHEET_NAME);
    var sheet = getOrCreateSheet(sheetName);
    var tz = getSpreadsheet().getSpreadsheetTimeZone() || "Asia/Kolkata";

    if (action === "create_book") {
      return jsonOut({ ok: true, sheet: sheet.getName(), created: true });
    }

    if (action === "update") {
      var oldEntry = data.oldEntry;
      var entry = data.entry || {};
      var lastRow = sheet.getLastRow();
      if (lastRow >= 2 && oldEntry) {
        var values = sheet.getRange(2, 1, lastRow - 1, 5).getValues();
        for (var i = values.length - 1; i >= 0; i--) {
          var rowObj = normalizeRow(values[i], tz);
          if (entriesMatch(rowObj, oldEntry)) {
            sheet.getRange(i + 2, 1, 1, 5).setValues([[
              entry.date || "",
              entry.type || "+",
              entry.detail || "",
              Number(entry.amount || 0),
              entry.timestamp || new Date().toISOString()
            ]]);
            return jsonOut({ ok: true, action: "update", sheet: sheet.getName(), row: i + 2 });
          }
        }
      }
      // Fallback: append if old row not found
      sheet.appendRow([
        entry.date || "",
        entry.type || "+",
        entry.detail || "",
        Number(entry.amount || 0),
        entry.timestamp || new Date().toISOString()
      ]);
      return jsonOut({ ok: true, action: "update_appended", sheet: sheet.getName() });
    }

    if (action === "delete") {
      var target = data.entry || {};
      var dLast = sheet.getLastRow();
      if (dLast >= 2) {
        var dValues = sheet.getRange(2, 1, dLast - 1, 5).getValues();
        for (var j = dValues.length - 1; j >= 0; j--) {
          var dRowObj = normalizeRow(dValues[j], tz);
          if (entriesMatch(dRowObj, target)) {
            sheet.deleteRow(j + 2);
            return jsonOut({ ok: true, action: "delete", sheet: sheet.getName(), row: j + 2 });
          }
        }
      }
      return jsonOut({ ok: true, action: "delete_not_found", sheet: sheet.getName() });
    }

    // Default: add row
    var addEntry = data.entry || data;
    sheet.appendRow([
      addEntry.date || "",
      addEntry.type || "+",
      addEntry.detail || "",
      Number(addEntry.amount || 0),
      addEntry.timestamp || new Date().toISOString()
    ]);
    return jsonOut({ ok: true, action: "add", sheet: sheet.getName() });
  } catch (err) {
    return jsonOut({ ok: false, error: String(err) });
  }
}