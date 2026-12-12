</div>

<div align="center">

![:name](https://count.getloli.com/@astrbot_plugin_zanwo?name=astrbot_plugin_zanwo&theme=minecraft&padding=7&offset=0&align=top&scale=1&pixelated=1&darkmode=auto)

# astrbot_plugin_zanwo

_✨ [astrbot](https://github.com/AstrBotDevs/AstrBot) 赞我插件 ✨_

[![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-blue.svg)](https://www.python.org/)
[![GitHub](https://img.shields.io/badge/作者-Futureppo-blue)](https://github.com/Futureppo)
[![GitHub](https://img.shields.io/badge/作者-Zhalslar-blue)](https://github.com/Zhalslar)

</div>

## 📦 插件简介

【仅QQ】QQ名片赞，同时用户可以订阅点赞，订阅后bot每天自动为用户点赞。可在 控制面板>插件配置 开启白名单群聊, 开启后只有在白名单群聊中才能使用插件。支持黑名单用户，黑名单中的人既不能使用点赞功能，也不会被点赞（含 @点赞 与订阅自动点赞）。

## ⌨️ 命令

|     命令      |      说明        |
|:-------------:|:------------------------------------:|
|     赞我       | 给用户点赞（可不带前缀）  |
|     赞@XXX       | 给用户点赞，可以同时@多个人  |
| /订阅点赞      | 订阅后bot每天自动为用户点赞    |
| /取消订阅点赞   | 取消订阅后bot每天不再自动为用户点赞 |
| /订阅点赞列表   | 查看当前订阅点赞的用户ID列表 |
| /谁赞了bot      | 查看谁赞了bot |
| /拉黑点赞 @XXX 或 QQ号 | 【管理员】加入黑名单，支持一次多个；命中后该用户不能点赞、也不会被点赞，并自动取消其订阅 |
| /取消拉黑点赞 @XXX 或 QQ号 | 【管理员】移出黑名单 |
| /点赞黑名单     | 【管理员】查看当前黑名单 |

## 🚫 黑名单

- 配置项 `black_list_users`：直接填 QQ 号列表，等效于用命令维护
- 黑名单用户发送 `赞我` / `赞@XXX` / `/订阅点赞` 均**静默忽略**（不回复，避免被针对感），只在日志里留一行记录
- 其他人 `@黑名单用户` 时，该目标会被剔除；若没剩下任何人可赞，则不回复
- 每天的订阅自动点赞同样会跳过黑名单里的人

## 📌 注意事项

- 点赞限制：非好友每天只能点50人，每人50个赞

## ❓ 常见问题

### Q: 为什么点赞失败？

- 可能是因为用对方隐私设置未开启陌生人点赞权限，
- 或者已达到QQ点赞次数限制
- 或者是你没加bot好友，而bot今日给陌生人点赞量也已到达上限

---

## 🐔 联系作者

- **反馈**：欢迎在 [GitHub Issues](https://github.com/Futureppo/astrbot_plugin_zanwo/issues) 提交问题或建议

---

## 🌟 支持

- Star 这个项目！

## 📜 开源协议

本项目采用 [MIT License](LICENSE)
