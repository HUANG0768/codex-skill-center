# Codex Skill Center

[English](README.md) | [简体中文](README.zh-CN.md)

一个注重隐私的本地 Codex Skill 看板，用于浏览和安全管理已安装的 Skill。

Codex Skill Center 会扫描 Codex 的标准 Skill 目录，按照安装类型分类，展示中英文描述和近 30 天可观测使用次数，并为允许移除的 Skill 和插件提供受保护的管理操作。

## 功能

- Apple 风格的响应式看板，支持浅色和深色模式
- 根据安装类型分类，并显示各分类数量
- 支持中文和英文描述，Skill 名称保持原文
- 根据明确的 `$skill` 引用和可识别的 `SKILL.md` 读取，统计近 30 天可观测使用次数
- 个人独立 Skill 支持可恢复移除
- 通过 Codex CLI 正规卸载插件
- 系统、官方内置和 OpenAI 官方精选 Skill 默认受保护
- 仅在 Skill 明确提供可靠仓库地址时显示 GitHub 链接
- 生成的看板不包含对话正文

## 隐私说明

使用次数统计会读取 `~/.codex/sessions` 和 `~/.codex/archived_sessions` 下的本地 JSONL 记录。生成的看板只保存聚合次数和时间戳，不会包含对话正文。

管理服务默认只监听 `127.0.0.1`，并使用随机会话令牌。请勿将管理服务暴露到公共网络。

## 从 Marketplace 安装

克隆仓库、注册 Marketplace，然后安装插件：

```bash
git clone https://github.com/HUANG0768/codex-skill-center.git
codex plugin marketplace add ./codex-skill-center
codex plugin add skill-center@codex-skill-center
```

安装完成后，请新建一个 Codex 任务，以便加载新的 Skill。

## 使用方法

在 Codex 中输入：

```text
使用 $skill-center 打开我的 Skill Center 看板。
```

也可以直接生成只读看板：

```bash
python3 plugins/skill-center/skills/skill-center/scripts/build_dashboard.py --days 30 --open
```

启动带管理能力的看板：

```bash
python3 plugins/skill-center/skills/skill-center/scripts/manage_dashboard.py --days 30 --open
```

## 管理规则

| 安装类型 | 看板操作 |
|---|---|
| 个人 Skill | 移入可恢复的 Skill Center 回收站 |
| 个人插件 | 卸载所属插件 |
| 第三方插件 | 卸载所属插件 |
| OpenAI 官方精选插件 | 受保护 |
| 官方内置 | 受保护 |
| 系统 Skill | 受保护 |

个人独立 Skill 会移动到 `~/.codex/skill-center/trash`，不会被永久删除。Skill Center 不会直接删除插件缓存目录。

## 本地开发

插件只使用 Python 标准库，不需要安装额外的运行时依赖。

```bash
python3 plugins/skill-center/skills/skill-center/scripts/scan_skills.py --format json
python3 plugins/skill-center/skills/skill-center/scripts/build_dashboard.py --days 30 --output /tmp/skill-center.html
```

提交改动前，请参阅 [CONTRIBUTING.md](CONTRIBUTING.md) 中的验证和 Pull Request 指南。

## 许可证

[MIT](LICENSE)
