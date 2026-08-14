# Baidu Map URI Builder

纯静态的百度地图跳转落地页生成器。给定一批 POI（百度 bd09ll 坐标），生成**单个自包含 HTML**，在浏览器或微信内点击即可跳转百度地图进行标点、导航或定位。

## 定位

- **输入**：一份 POI JSON（字段见下方「数据格式」）
- **输出**：单个 `index.html`，数据内联、零后端、零 CDN、零外网依赖
- **场景**：分享链接/二维码，用户点开即可跳百度地图（尤其针对微信内置浏览器）

一句话：**把一批 POI 变成一个能直接部署到任意静态托管的导航落地页。**

## 快速开始

```bash
python generate.py pois.example.json index.html
```

省略参数等价于 `python generate.py pois.example.json index.html`。

生成后直接双击 `index.html` 打开，或部署到任意静态托管（Nginx / GitHub Pages / OSS / CDN）。

## 每个 POI 的 6 种跳转

| 按钮 | 底层接口 | 说明 |
|---|---|---|
| 标点 | Web URI `api.map.baidu.com/marker` | 网页版打点弹窗 |
| 详情 | Web URI `api.map.baidu.com/place/detail` | 网页版 POI 详情页 |
| 导航 | Web URI `api.map.baidu.com/direction` | 网页版路线规划，origin 可选 |
| 应用跳转 | 应用宝 `microdown.yyb.qq.com` + 客户端 scheme | 微信内唤起 App（驾车走免起点 `navi`，步行/公交走 `direction`） |
| 定位页 | 客户端 `baidumap://map/place/detail` | 只定位不导航，用户自己点"去这里" |
| 微信唤起 | `WeixinJSBridge` 探测 | 调试用，附桥检测面板 |

## 数据格式

```json
{
  "center": { "lat": 29.8730, "lng": 121.5450 },
  "keywords": ["地标", "景点"],
  "pois": [
    {
      "name": "宁波鼓楼",
      "address": "宁波市海曙区公园路2号",
      "lat": 29.8788,
      "lng": 121.5467,
      "uid": "demo_uid_001",
      "keyword": "地标",
      "area": "海曙区",
      "city": "宁波市",
      "tag": "地标;城墙"
    }
  ]
}
```

- `lat` / `lng`：**bd09ll 百度经纬度坐标**（先纬度后经度）
- `uid`：POI 的百度唯一 ID，用于详情页与精确定位；可留空（"定位页"会自动降级为打点）
- `keyword` / `area` / `city` / `tag`：用于展示与筛选，均非必填

## 坐标体系

所有跳转默认按 **bd09ll（百度经纬度坐标）** 处理，无需坐标转换。

如果数据是 gcj02 / wgs84，需要先在生成前转换到 bd09ll，或自行在模板的 scheme 里加 `coord_type`。

## 微信内跳地图的关键结论

- 微信内置浏览器会**静默拦截**第三方 URL Scheme，普通网页无法直接 `location = 'baidumap://'` 唤起 App。
- 微信「离开微信、在浏览器打开」提示，只对腾讯白名单域名开放，第三方域名无法触发。
- 微信私有 JSBridge 的 `openUrlByExtBrowser` / `launchApplication` 仅注入到腾讯白名单域名，普通域名下 `WeixinJSBridge` 上**不存在**这些方法。
- 因此微信内跳第三方地图的可行做法是：**走应用宝微下载落地页 `microdown.yyb.qq.com/o/simple.jsp`**，把客户端 scheme 整体 URL 编码塞进 `android_schema` 参数。

本工具「应用跳转」和「定位页」两个按钮即封装了这条应用宝直连链路。

## 已知边界

- `android_schema` 只对 Android 生效，iOS 需用 `ios_schema` 单独拼接（本工具未实现，可自行扩展）。
- 客户端 `baidumap://map/direction` 的 `origin` 为**必选**；免起点只有驾车 `navi` 接口支持。步行/公交免起点依赖百度地图用当前位置兜底，**非官方保证，需真机验证**。
- 示例数据 `uid` 为占位符，仅供演示 URL 结构；真实使用需用百度地图检索接口返回的真实 `uid` 才能精确定位。

## 免责声明

`pois.example.json` 中的 POI 为宁波的公共地标（天一阁/鼓楼/老外滩等），坐标为近似值、`uid` 为占位符，仅供演示 URL 结构，请替换为你自己的真实数据。

## License

MIT
