<div align="center">

# GG Poker RTA

**基于在线 API 的 GGPoker 全自动实时辅助（RTA）开源示例工程**

简体中文 | [English](./README_EN.md)

[![API](https://img.shields.io/badge/API-PokerAI%20Online-brightgreen)](#源码与-api-入口)
[![Engine](https://img.shields.io/badge/Code-gg--poker--engine-blueviolet)](https://github.com/gebilaoman/gg-poker-engine)
[![Automation](https://img.shields.io/badge/Mode-Full%20Automation-blue)](#核心特性)
[![Architecture](https://img.shields.io/badge/Architecture-Cloud%20API%20Only-orange)](#架构设计理念)

</div>

---

> ⚠️ **用途声明 / Purpose Statement**
>
> 本项目仅用于技术研究、德州扑克 GTO 策略分析与在线 API 集成学习，不构成任何形式的违规工具。请开发者在使用与二次开发过程中严格遵守所在地区法律法规及各平台服务条款。

---

## 项目简介

**GG Poker RTA** 是一个面向德州扑克工具开发者与 AI 策略研究者的**公开开源示例工程**，专注于展示如何通过**纯在线 API** 实现 **GGPoker 场景下的全自动实时辅助（Real-Time Assistance, RTA）** 决策流程。

如果你正在寻找 **GGPoker RTA 开发方案**、**GG扑克实时辅助接入示例** 或 **德州扑克在线 GTO 求解 API**，本项目旨在为你提供一个**极简、透明、易运行**的参考实现：

- **纯开源接入示例**：围绕 **[PokerAI API 控制台](https://pokerai.bet/dashboard?lang=zh-Hans)** 构建的轻量级实时辅助（RTA）接入方案，客户端与引擎实现源码已独立托管至 **[gg-poker-engine](https://github.com/gebilaoman/gg-poker-engine)**。
- **在线 API 驱动**：实时 GTO 决策与自动化策略计算均由云端接口提供（前往控制台即可获取 API Key 与接入文档）。
- **零本地计算负担**：无需在本地部署求解器（Local Solver）、维护翻前查表数据库（Preflop DB）或编写复杂规则引擎，所有实时策略均通过在线 API 获取。
- **开箱即用导向**：工程聚焦于轻量级请求封装、牌局状态输入、在线决策接收与自动化动作调度，让开发者无需配置复杂环境即可快速跑通全自动决策闭环。

---

## 实机演示

https://github.com/user-attachments/assets/d353dd74-61cf-499d-bfd8-38daad34f13b

---

## 源码与 API 入口

- **客户端 / 引擎代码仓库**：[https://github.com/gebilaoman/gg-poker-engine](https://github.com/gebilaoman/gg-poker-engine)（包含客户端界面、窗口发现与引擎调度实现）
- **API 服务商控制台**：[https://pokerai.bet/dashboard?lang=zh-Hans](https://pokerai.bet/dashboard?lang=zh-Hans)
- **接入方式**：从 [`gg-poker-engine`](https://github.com/gebilaoman/gg-poker-engine) 获取客户端运行代码，并在 PokerAI 控制台注册获取 API 密钥与接口地址，即可调用实时 GTO 决策服务。

---

## 核心特性

- **🎯 全街道自动化能力展示**
  覆盖翻前（Preflop）到翻后（Flop / Turn / River）完整牌局流程，演示从牌局状态输入到推荐动作与下注尺度（Sizing）输出的全自动决策链路。
- **☁️ 纯在线 API 驱动（No Local Solver / No Local DB）**
  不在客户端存储海量策略表，也不消耗本地 CPU/内存进行博弈树求解；一次 HTTP/API 请求即可获取实时 GTO 策略分布与最优建议动作。
- **⚡ 极简架构，易于二次开发**
  相比传统厚重的桌面端架构，本项目聚焦核心接入链路，依赖极少、代码直观，便于快速理解协议并集成到自己的项目（Python / TS / Go / 桌面端等）。
- **🔓 模块化开源，持续完善**
  代码实现托管于 **[gg-poker-engine](https://github.com/gebilaoman/gg-poker-engine)**，结构清晰、易于扩展，欢迎通过 Issue 或 PR 交流。

---

## 架构设计理念

传统本地型 Poker RTA 工程通常存在部署复杂、硬件门槛高、策略库体积庞大等问题。本项目采用**端云分离**的极简架构：

```mermaid
flowchart TD
    A["牌局状态 / 画面输入"] --> B["gg-poker-engine 客户端"]
    B -- "HTTPS / JSON 请求" --> C["PokerAI 在线 API 云端引擎"]
    C -- "推荐动作 / 频率 / Sizing" --> B
    B --> D["自动化动作调度 (Fold / Call / Raise)"]
```

- **客户端（[gg-poker-engine](https://github.com/gebilaoman/gg-poker-engine)）**：负责窗口识别、牌局状态标准化、API 鉴权请求、决策结果解析及自动化流程调度。
- **服务端（在线 API）**：负责全部 GTO 策略计算、范围分析与实时决策输出。

---

## 适用场景与人群

- 探索 **GGPoker 实时辅助（RTA）**、**德州扑克自动决策工作流** 的技术开发者与爱好者
- 不想自建庞大本地求解集群，希望直接接入 **在线 GTO / Poker Solver API** 的独立开发团队
- 需要快速验证 **德州扑克自动化策略效果** 的算法与策略研究者

---

## 关键词检索（Keywords）

`GG Poker RTA` · `GGPoker RTA` · `GG扑克实时辅助` · `GG扑克自动化` · `GGPoker API` · `GGPoker 全自动` · `Poker Automation` · `德州扑克 RTA` · `德州扑克 GTO API` · `Texas Hold'em RTA` · `Poker Solver API` · `Online GTO API`

---

## 开源协议

本项目基于 [Apache License 2.0](./LICENSE) 开源：

- 允许自由用于学习、研究、商业集成与二次开发；
- 进行分发、引用或二次开发时，须保留原有版权声明、[LICENSE](./LICENSE) 与 [NOTICE](./NOTICE) 来源归属文件，并在修改过的文件中注明变更记录；
- 使用本仓库代码时，请同时遵守相关法律法规及目标平台的服务条款。
