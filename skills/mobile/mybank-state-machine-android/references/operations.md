# 操作配方（实测）

环境：PZ261A，Android 16，网商银行 4.7.48，屏幕 1200x2670。

## 连接

```
phone_connect {"task":"读取网商银行余额","own_screen":true}
```

必须 `own_screen: true`。虚拟屏上银行 app 不显示或触发录屏检测。

## 启动

```
phone_launch {"app":"网商银行"}
```

包名 `com.mybank.android.phone`。若提示 `No installed app is named 建设银行` 之类，用 `phone_apps` 查准确名称。

## 首页 → 我的

```
phone_tap {"x":1080,"y":2451}
```

验证：出现 `资产总览（元）`。

## 我的 → 资产总览

```
phone_tap {"x":210,"y":650}
```

验证：出现 `我的资产(元)` 与 `资产分布`。

## 读余额

```
phone_observe {"ocr":true}
```

取：
- `我的资产(元), 15,966.02`
- `余利宝, 金额, 13,006.54`
- `周利宝, 金额, 2,959.48`
- `昨日收益, +0.40`

数字用正则 `[\d,]+\.\d{2}` 抓，千分位去掉。

## 登录 handoff

```
phone_handoff {"reason":"网商银行需要登录，请用密码/指纹登录后交回"}
```

返回后重新 observe；不要保存、代填任何凭据。

## 录屏拦截

```
phone_release
```

然后让用户自己打开 app 读数。不要尝试关闭检测、改系统设置或换注入方式。
