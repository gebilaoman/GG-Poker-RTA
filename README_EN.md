<div align="center">

# GG Poker RTA

**An Open-Source Demo Showcasing Full-Automation Capabilities via the GG Poker RTA Online API**

[简体中文](./README.md) | English

[![API](https://img.shields.io/badge/API-PokerAI%20Online-brightgreen)](#source-code--api-access)
[![Engine](https://img.shields.io/badge/Code-gg--poker--engine-blueviolet)](https://github.com/gebilaoman/gg-poker-engine)
[![Automation](https://img.shields.io/badge/Mode-Full%20Automation-blue)](#key-features)
[![Architecture](https://img.shields.io/badge/Architecture-Cloud%20API%20Only-orange)](#architecture-overview)

</div>

---

> ⚠️ **Purpose Statement**
>
> This project is intended strictly for technical research, Texas Hold'em GTO strategy analysis, and online API integration learning. It does not constitute a cheating tool or prohibited assistance. Users and developers must comply with all applicable local laws and platform Terms of Service.

---

## Overview

**GG Poker RTA** is a public, developer-oriented open-source demo repository built to showcase how to implement **fully automated Real-Time Assistance (RTA)** workflows for **GGPoker** scenarios using a **purely online API**.

If you are a developer searching for **GGPoker RTA integration**, **Texas Hold'em real-time assistant architecture**, or a **cloud GTO Poker Solver API**, this project provides a minimal, clean, and runnable reference implementation:

- **Open-Source API Client**: A lightweight Real-Time Assistance (RTA) reference architecture built around **[PokerAI Dashboard](https://pokerai.bet/dashboard?lang=zh-Hans)**, with the client & engine source code hosted at **[gg-poker-engine](https://github.com/gebilaoman/gg-poker-engine)**.
- **Online API Driven**: All real-time GTO decisions and automated strategy outputs are powered by the cloud API (visit the dashboard to obtain your API key and endpoint docs).
- **Zero Local Solving or Database Overhead**: No need to deploy local solvers, maintain preflop lookup databases, or build complex offline rule engines—every strategy decision is fetched online.
- **Minimal & Easy to Run**: Focused purely on lightweight state formatting, API invocation, response parsing, and automation loop demonstration so developers can validate end-to-end automation without complex local setup.

---

## Live Demo

https://github.com/user-attachments/assets/d353dd74-61cf-499d-bfd8-38daad34f13b

---

## Source Code & API Access

- **Client / Engine Repository**: [https://github.com/gebilaoman/gg-poker-engine](https://github.com/gebilaoman/gg-poker-engine) (client UI, window discovery, and engine orchestration source code)
- **API Dashboard**: [https://pokerai.bet/dashboard?lang=zh-Hans](https://pokerai.bet/dashboard?lang=zh-Hans)
- **Quick Onboarding**: Clone the client engine from [`gg-poker-engine`](https://github.com/gebilaoman/gg-poker-engine), sign in to the PokerAI dashboard to get your API key and endpoint details, and connect them to call the real-time GTO decision API.

---

## Key Features

- **🎯 Full-Street Automation Showcase**
  Covers complete hand flows across Preflop, Flop, Turn, and River, illustrating the automated pipeline from table state input to recommended action and bet sizing output.
- **☁️ 100% Online API-Driven (No Local Solver / No Local DB)**
  No massive local range tables or local CPU/RAM-heavy game-tree solving. A single HTTP API call returns real-time GTO action frequencies and optimal action recommendations.
- **⚡ Clean & Developer-Friendly Codebase**
  Compared with heavyweight desktop clients, this project stays focused on the core integration pipeline with minimal dependencies—making it easy to read, test, and adapt into Python, TypeScript, Go, or custom automation workflows.
- **🔓 Modular & Actively Maintained**
  The implementation is maintained in **[gg-poker-engine](https://github.com/gebilaoman/gg-poker-engine)** with a clean modular layout for extensibility. Issues and pull requests are welcome.

---

## Architecture Overview

Traditional local poker RTA tools suffer from heavy solver dependencies, complex deployment, and large local databases. This project demonstrates a clean **cloud-first** architecture:

```mermaid
flowchart TD
    A["Table State / Screen Input"] --> B["gg-poker-engine Client"]
    B -- "HTTPS / JSON Request" --> C["PokerAI Online API Engine"]
    C -- "Action / Mix / Sizing / EV" --> B
    B --> D["Automated Action Dispatch (Fold / Call / Raise)"]
```

- **Client ([gg-poker-engine](https://github.com/gebilaoman/gg-poker-engine))**: Handles window discovery, table state serialization, API authentication, remote calls, and automated decision dispatch.
- **Cloud API**: Handles all GTO range lookups, postflop solving, and real-time strategy generation.

---

## Use Cases & Audience

- Developers and researchers exploring **GGPoker Real-Time Assistance (RTA)** and **automated Texas Hold'em decision pipelines**
- Independent teams who prefer calling a **ready-to-use online GTO / Poker API** rather than maintaining local solver clusters
- Strategy researchers evaluating **automated poker workflows** via REST/HTTP APIs

---

## Keywords

`GG Poker RTA` · `GGPoker RTA` · `GGPoker API` · `GGPoker Automation` · `Full Automation` · `Texas Hold'em RTA` · `Poker Real-Time Assistant` · `GTO Solver API` · `Online Poker API` · `6-Max Poker`

---

## License

This project is open-sourced under the [Apache License 2.0](./LICENSE):

- Free to use for learning, research, commercial integration, and derivative works;
- Any redistribution, citation, or derivative work must retain the original copyright notices, [LICENSE](./LICENSE), and the [NOTICE](./NOTICE) attribution file, and carry prominent notices on any modified files;
- Users must also comply with all applicable laws and platform Terms of Service.