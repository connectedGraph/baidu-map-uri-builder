# -*- coding: utf-8 -*-
"""百度地图跳转落地页生成器（纯静态单文件）。

读取一份 POI JSON（百度 bd09ll 坐标），生成单个自包含 HTML：
  - 数据内联，零后端、零 CDN、零外网依赖，双击 file:// 或任意静态托管均可打开
  - 每行 POI 提供 6 种跳转：标点 / 详情 / 导航 / 应用跳转 / 定位页 / 微信唤起
  - 内置微信桥调试面板（WeixinJSBridge 探测）

用法：
    python generate.py <pois.json> <index.html>
    省略参数时等价于：python generate.py pois.example.json index.html

输入 JSON 结构见 pois.example.json，POI 字段：
    name / address / lat / lng / uid / keyword / area / city / tag
"""
import json
import sys

# 只保留渲染需要的字段，压缩体积
KEEP = ("name", "address", "lat", "lng", "uid", "keyword", "area", "city", "tag")


def main():
    if len(sys.argv) >= 3:
        src, out = sys.argv[1], sys.argv[2]
    else:
        src, out = "pois.example.json", "index.html"

    d = json.load(open(src, encoding="utf-8"))
    pois = [{k: p.get(k) for k in KEEP} for p in d["pois"]]
    center = d.get("center")
    keywords = d.get("keywords") or []

    data_json = json.dumps(pois, ensure_ascii=False, separators=(",", ":"))
    kw_json = json.dumps(keywords, ensure_ascii=False)
    center_json = json.dumps(center, ensure_ascii=False)

    html = TEMPLATE.replace("__POIS__", data_json)
    html = html.replace("__KEYWORDS__", kw_json)
    html = html.replace("__CENTER__", center_json)
    html = html.replace("__TOTAL__", str(len(pois)))

    open(out, "w", encoding="utf-8").write(html)
    print(f"written {out}: {len(pois)} POIs, {len(html.encode('utf-8'))} bytes")


TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>百度地图跳转落地页</title>
<style>
  * { box-sizing: border-box; }
  body { font-family: -apple-system, "Segoe UI", "Microsoft YaHei", sans-serif; margin: 0; background: #f8fafc; color: #1e293b; }
  .wrap { max-width: 1080px; margin: 0 auto; padding: 24px 16px 48px; }
  h1 { font-size: 22px; margin: 0 0 6px; }
  .sub { color: #64748b; font-size: 13px; margin: 0 0 20px; }
  .card { background: #fff; border: 1px solid #e2e8f0; border-radius: 10px; padding: 20px; margin-bottom: 20px; }
  .card h2 { font-size: 15px; margin: 0 0 14px; color: #0f172a; }
  .row { display: flex; flex-wrap: wrap; gap: 16px; }
  .field { flex: 1 1 200px; }
  .field label { display: block; font-size: 12px; font-weight: 600; color: #475569; margin-bottom: 6px; }
  .field label .hint { font-weight: 400; color: #94a3b8; }
  .field input, .field select { width: 100%; border: 1px solid #cbd5e1; border-radius: 6px; padding: 8px 10px; font-size: 13px; }
  .field input:focus, .field select:focus { outline: none; border-color: #2563eb; box-shadow: 0 0 0 2px rgba(37,99,235,.15); }

  /* debug */
  .debug { background: #fffbeb; border: 1px solid #fde68a; }
  .debug-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; }
  .debug-head h2 { margin: 0; }
  .btn { border: none; border-radius: 6px; padding: 8px 14px; font-size: 13px; font-weight: 600; cursor: pointer; }
  .btn-amber { background: #d97706; color: #fff; }
  .btn-amber:hover { background: #b45309; }
  .bridge-info { font-family: monospace; font-size: 12px; color: #78350f; line-height: 1.7; }
  .log { margin-top: 12px; background: #0b1220; color: #4ade80; border-radius: 8px; padding: 12px; font-family: monospace; font-size: 12px; max-height: 180px; overflow-y: auto; line-height: 1.6; }

  /* search */
  .search-box input { width: 100%; border: 1px solid #cbd5e1; border-radius: 6px; padding: 9px 12px; font-size: 13px; }
  .kw-tags { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }
  .kw { padding: 4px 10px; border-radius: 20px; font-size: 12px; cursor: pointer; background: #eef2f7; color: #475569; border: 1px solid transparent; }
  .kw.on { background: #2563eb; color: #fff; }
  .stat { font-size: 12px; color: #64748b; margin-top: 12px; }

  /* table */
  table { width: 100%; border-collapse: collapse; font-size: 13px; }
  th, td { padding: 12px; text-align: left; border-bottom: 1px solid #e2e8f0; vertical-align: top; }
  th { background: #f1f5f9; font-size: 12px; color: #475569; text-transform: uppercase; letter-spacing: .02em; }
  .name { font-weight: 600; color: #0f172a; }
  .addr { font-size: 12px; color: #64748b; margin-top: 4px; }
  .tag { display: inline-block; font-size: 10px; background: #eef2f7; color: #64748b; padding: 2px 7px; border-radius: 4px; margin: 4px 4px 0 0; }
  .coord { font-family: monospace; font-size: 12px; color: #64748b; white-space: nowrap; }
  .links { display: flex; flex-wrap: wrap; gap: 6px; }
  .links a, .links button { display: inline-flex; align-items: center; padding: 6px 10px; border-radius: 6px; font-size: 12px; font-weight: 600; text-decoration: none; cursor: pointer; border: 1px solid; background: #fff; }
  .lk-marker { color: #2563eb; border-color: #2563eb; }
  .lk-detail { color: #4f46e5; border-color: #4f46e5; }
  .lk-nav { color: #059669; border-color: #059669; }
  .lk-wx { color: #e11d48; border-color: #e11d48; }
  .lk-app { color: #ea580c; border-color: #ea580c; }
  .lk-loc { color: #0891b2; border-color: #0891b2; }
  .links a:hover, .links button:hover { opacity: .8; }

  /* pagination */
  .pager { display: flex; align-items: center; gap: 8px; margin-top: 16px; font-size: 13px; flex-wrap: wrap; }
  .pager button { border: 1px solid #cbd5e1; background: #fff; border-radius: 6px; padding: 6px 12px; font-size: 13px; cursor: pointer; }
  .pager button:disabled { opacity: .4; cursor: default; }
  .pager .pg-info { color: #475569; }
  .empty { text-align: center; color: #94a3b8; padding: 40px; }
</style>
</head>
<body>
<div class="wrap">
  <h1>百度地图跳转落地页</h1>
  <p class="sub">纯静态单文件 · 免 AK · 数据内联（<span id="total">__TOTAL__</span> 个 POI）· 坐标 bd09ll</p>

  <!-- 微信桥调试面板 -->
  <div class="card debug">
    <div class="debug-head">
      <h2>微信桥调试面板</h2>
      <button class="btn btn-amber" onclick="detectBridge()">检测微信桥</button>
    </div>
    <div class="bridge-info" id="bridgeInfo"></div>
    <div class="log" id="log"></div>
  </div>

  <!-- 配置 -->
  <div class="card">
    <h2>跳转配置</h2>
    <div class="row">
      <div class="field">
        <label>调用来源 src <span class="hint">(统计必填)</span></label>
        <input id="src" value="webapp.demo.app">
      </div>
      <div class="field">
        <label>路线起点 origin <span class="hint">(可选，留空让用户自行定位)</span></label>
        <input id="origin" value="" placeholder="留空则起点由地图自动定位">
      </div>
      <div class="field">
        <label>导航模式 mode</label>
        <select id="mode">
          <option value="driving">驾车 driving</option>
          <option value="transit">公交 transit</option>
          <option value="walking">步行 walking</option>
        </select>
      </div>
    </div>
  </div>

  <!-- 搜索 / 筛选 -->
  <div class="card">
    <h2>搜索与筛选</h2>
    <div class="search-box"><input id="q" placeholder="按名称 / 地址搜索..." oninput="onFilter()"></div>
    <div class="kw-tags" id="kwTags"></div>
    <div class="stat" id="stat"></div>
  </div>

  <!-- 表格 -->
  <div class="card">
    <div style="overflow-x:auto;">
      <table>
        <thead>
          <tr><th>POI 名称及地址</th><th>坐标</th><th>跳转</th></tr>
        </thead>
        <tbody id="tbody"></tbody>
      </table>
    </div>
    <div class="pager" id="pager"></div>
  </div>
</div>

<script>
var POIS = __POIS__;
var KEYWORDS = __KEYWORDS__;
var CENTER = __CENTER__;
var selectedKw = [];
var page = 1, pageSize = 15;

function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]; }); }
function log(msg) { var el = document.getElementById('log'); el.innerHTML += '&gt; ' + esc(msg) + '<br>'; el.scrollTop = el.scrollHeight; }
function isWechat() { return /MicroMessenger/i.test(navigator.userAgent); }

/* ---- 微信桥检测 ---- */
function detectBridge() {
  log('--- 检测微信桥 ---');
  var isWx = isWechat();
  log('UA 含 MicroMessenger: ' + isWx);
  var wb = window.WeixinJSBridge;
  var info = document.getElementById('bridgeInfo');
  if (!wb) {
    log('window.WeixinJSBridge 不存在');
    info.innerHTML = '微信环境: <b>' + (isWx ? '是' : '否') + '</b> · WeixinJSBridge 就绪: <b>否</b> · 可用方法: (无)';
    if (isWx) log('提示: 在微信内仍无桥，可能是桥未注入、非公网 HTTPS 域名、或微信版本差异');
    return;
  }
  log('WeixinJSBridge 存在, 类型: ' + typeof wb);
  var methods = [];
  ['invoke','call','on','openUrlByExtBrowser','launchApplication','getInstallState'].forEach(function(k){
    if (wb[k] !== undefined) methods.push(k + ':' + typeof wb[k]);
  });
  log('方法: ' + (methods.join(', ') || '(无)'));
  info.innerHTML = '微信环境: <b>' + (isWx ? '是' : '否') + '</b> · WeixinJSBridge 就绪: <b>是</b> · 方法: ' + esc(methods.join(', '));
  if (typeof wb.invoke === 'function') {
    try {
      wb.invoke('openUrlByExtBrowser', {}, function(res){ log('openUrlByExtBrowser 回调: ' + JSON.stringify(res)); });
    } catch(e) { log('invoke 异常: ' + e.message); }
  }
}

/* ---- 跳转 URL ---- */
function getSrc() { return document.getElementById('src').value.trim() || 'webapp.demo.app'; }
function getMode() { return document.getElementById('mode').value; }
function getOrigin() { return document.getElementById('origin').value.trim(); }
function markerUrl(p) {
  return 'https://api.map.baidu.com/marker?location=' + p.lat + ',' + p.lng +
    '&title=' + encodeURIComponent(p.name) + '&content=' + encodeURIComponent(p.address || '') +
    '&output=html&src=' + encodeURIComponent(getSrc());
}
function detailUrl(p) {
  return p.uid ? 'https://api.map.baidu.com/place/detail?uid=' + p.uid + '&output=html&src=' + encodeURIComponent(getSrc()) : '';
}
function directionUrl(p) {
  // Web URI 的 direction：origin 可选，留空则网页版自行定位
  var url = 'https://api.map.baidu.com/direction?destination=' + p.lat + ',' + p.lng +
    '&mode=' + getMode() + '&output=html&src=' + encodeURIComponent(getSrc());
  var o = getOrigin();
  if (o) url += '&origin=' + encodeURIComponent(o);
  if (p.city) url += '&region=' + encodeURIComponent(p.city);
  return url;
}
function baiduScheme(p) {
  return 'baidumap://map/direction?mode=' + getMode() + '&destination=' + p.lat + ',' + p.lng + '&coord_type=bd09ll';
}
function microdownUrl(p) {
  var m = getMode();
  var scheme;
  if (m === 'driving') {
    // 驾车导航 navi：无 origin，起点自动定位（官方唯一免起点接口）
    scheme = 'baidumap://map/navi?query=' + encodeURIComponent(p.name)
      + '&location=' + p.lat + ',' + p.lng
      + (p.uid ? '&uid=' + p.uid : '')
      + '&coord_type=bd09ll&src=andr.demo.app';
  } else {
    // 步行/公交/骑行：direction 接口，origin 省略赌百度地图用当前位置兜底（非官方支持，需真机验证）
    var dest = 'name:' + p.name + '|latlng:' + p.lat + ',' + p.lng;
    scheme = 'baidumap://map/direction?mode=' + m
      + '&destination=' + encodeURIComponent(dest)
      + '&coord_type=bd09ll&src=andr.demo.app';
  }
  return 'https://microdown.yyb.qq.com/o/simple.jsp?pkgname=com.baidu.BaiduMap&android_schema=' + encodeURIComponent(scheme) + '&src=' + encodeURIComponent(getSrc());
}
function microdownLocUrl(p) {
  // 只定位不导航：优先 POI 详情页（place/detail，自带"去这里"导航），无 uid 降级到打点 marker。
  var scheme;
  if (p.uid) {
    scheme = 'baidumap://map/place/detail?uid=' + p.uid + '&show_type=detail_bar&src=andr.demo.app';
  } else {
    scheme = 'baidumap://map/marker?location=' + p.lat + ',' + p.lng
      + '&title=' + encodeURIComponent(p.name)
      + '&content=' + encodeURIComponent(p.address || '')
      + '&coord_type=bd09ll&src=andr.demo.app';
  }
  return 'https://microdown.yyb.qq.com/o/simple.jsp?pkgname=com.baidu.BaiduMap&android_schema=' + encodeURIComponent(scheme) + '&src=' + encodeURIComponent(getSrc());
}

/* ---- 微信唤起 ---- */
function wechatLaunch(p) {
  log('--- 微信唤起 ---');
  log('POI: ' + p.name);
  var scheme = baiduScheme(p);
  log('目标 scheme: ' + scheme);
  var wb = window.WeixinJSBridge;
  if (!wb || typeof wb.invoke !== 'function') { log('✗ WeixinJSBridge 不可用，走 fallback'); fallbackLaunch(scheme); return; }

  log('尝试 openUrlByExtBrowser ...');
  try {
    wb.invoke('openUrlByExtBrowser', { url: scheme }, function(res){
      log('openUrlByExtBrowser 回调: ' + JSON.stringify(res));
      var err = res && res.err_msg ? res.err_msg : '';
      if (err.indexOf('fail') >= 0 || err.indexOf('not_allow') >= 0 || err.indexOf('denied') >= 0) {
        log('✗ 被拒，尝试 launchApplication');
        tryLaunchApplication(wb, scheme);
      } else {
        log('✓ openUrlByExtBrowser 可能成功');
      }
    });
  } catch(e) { log('openUrlByExtBrowser 异常: ' + e.message); tryLaunchApplication(wb, scheme); }
}
function tryLaunchApplication(wb, scheme) {
  log('尝试 launchApplication ...');
  try {
    wb.invoke('launchApplication', { schemeUrl: scheme }, function(res){
      log('launchApplication 回调: ' + JSON.stringify(res));
    });
  } catch(e) { log('launchApplication 异常: ' + e.message); fallbackLaunch(scheme); }
}
function fallbackLaunch(scheme) {
  log('走 fallback: location.href = scheme');
  try { window.location.href = scheme; } catch(e) { log('fallback 异常: ' + e.message); }
}

/* ---- 筛选与渲染 ---- */
function getTags(p) {
  var tags = [];
  if (p.keyword) tags.push(p.keyword);
  if (p.area) tags.push(p.area);
  if (p.tag) p.tag.split(';').slice(0,2).forEach(function(t){ if (t && tags.indexOf(t) < 0) tags.push(t); });
  return tags;
}
function filtered() {
  var q = (document.getElementById('q').value || '').toLowerCase().trim();
  return POIS.filter(function(p){
    if (selectedKw.length && selectedKw.indexOf(p.keyword) < 0) return false;
    if (q && !(p.name || '').toLowerCase().includes(q) && !(p.address || '').toLowerCase().includes(q)) return false;
    return true;
  });
}
function onFilter() { page = 1; render(); }
function toggleKw(kw) {
  var i = selectedKw.indexOf(kw);
  if (i >= 0) selectedKw.splice(i, 1); else selectedKw.push(kw);
  onFilter();
}
function render() {
  var list = filtered();
  var total = list.length;
  var pages = Math.max(1, Math.ceil(total / pageSize));
  if (page > pages) page = pages;
  var start = (page - 1) * pageSize;
  var slice = list.slice(start, start + pageSize);

  // 关键词标签
  var kwEl = document.getElementById('kwTags');
  kwEl.innerHTML = '';
  KEYWORDS.forEach(function(kw){
    var span = document.createElement('span');
    span.className = 'kw' + (selectedKw.indexOf(kw) >= 0 ? ' on' : '');
    span.textContent = kw;
    span.onclick = function(){ toggleKw(kw); };
    kwEl.appendChild(span);
  });

  // 统计
  document.getElementById('stat').textContent = '已筛选 ' + total + ' / ' + POIS.length + ' 个 POI' +
    (CENTER ? ' · 中心 ' + CENTER.lat.toFixed(4) + ',' + CENTER.lng.toFixed(4) : '');

  // 表格
  var tb = document.getElementById('tbody');
  if (!slice.length) {
    tb.innerHTML = '<tr><td colspan="3" class="empty">没有符合条件的结果</td></tr>';
  } else {
    // 用全局索引映射，避免把对象序列化进 onclick
    tb.innerHTML = slice.map(function(p, i){
      var key = '__p' + (start + i);
      window[key] = p;
      var tags = getTags(p).map(function(t){ return '<span class="tag">' + esc(t) + '</span>'; }).join('');
      var links = '<a class="lk-marker" href="' + markerUrl(p) + '" target="_blank">标点</a>';
      if (p.uid) links += ' <a class="lk-detail" href="' + detailUrl(p) + '" target="_blank">详情</a>';
      links += ' <a class="lk-nav" href="' + directionUrl(p) + '" target="_blank">导航</a>';
      links += ' <a class="lk-app" href="' + microdownUrl(p) + '" target="_blank">应用跳转</a>';
      links += ' <a class="lk-loc" href="' + microdownLocUrl(p) + '" target="_blank">定位页</a>';
      links += ' <button class="lk-wx" onclick="wechatLaunch(window.' + key + ')">微信唤起</button>';
      return '<tr>' +
        '<td><div class="name">' + esc(p.name) + '</div><div class="addr">' + esc(p.address) + '</div>' + tags + '</td>' +
        '<td class="coord">' + p.lat.toFixed(6) + ',' + p.lng.toFixed(6) + '</td>' +
        '<td><div class="links">' + links + '</div></td>' +
      '</tr>';
    }).join('');
  }

  // 分页
  var pg = document.getElementById('pager');
  pg.innerHTML = '';
  if (total > pageSize) {
    var prev = document.createElement('button'); prev.textContent = '上一页'; prev.disabled = (page === 1); prev.onclick = function(){ page--; render(); };
    var next = document.createElement('button'); next.textContent = '下一页'; next.disabled = (page === pages); next.onclick = function(){ page++; render(); };
    var info = document.createElement('span'); info.className = 'pg-info'; info.textContent = '第 ' + page + ' / ' + pages + ' 页（共 ' + total + ' 条）';
    pg.appendChild(prev); pg.appendChild(next); pg.appendChild(info);
  }
}

render();
</script>
</body>
</html>
"""


if __name__ == "__main__":
    main()
