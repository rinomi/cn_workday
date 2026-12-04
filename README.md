# 中国工作日

Home Assistant 自定义集成，使用 [Timor 节假日 API](https://timor.tech/api/holiday) 判断中国法定节假日和调休补班。接口不可用时使用已保存的缓存；当年数据不可用时按周一至周五判断，并在「修复」中提示。

## 安装

在 Home Assistant「设置 → Marketplace」选择「从链接添加」，输入本仓库地址，选择集成并安装。安装后按提示重启 Home Assistant，在「设置 → 设备与服务」添加「中国工作日」。旧版 Home Assistant 可使用 HACS 自定义仓库。

## 功能

- 工作日二值传感器：今天、明天是否为工作日。
- 下一个假期传感器和包含假期、补班日的日历。
- `cn_workday.check_date` 服务：查询指定日期。

## 更新

本仓库使用 GitHub Release 发布稳定版本。新版本出现后在 Home Assistant「设置 → 更新」手动安装，并按提示重启。
