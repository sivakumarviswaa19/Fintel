<div align="center">

<img src="https://capsule-render.vercel.app/api?type=slice&color=0:00C9A7,50:0B3D91,100:1A1A2E&height=280&section=header&text=FINTEL&fontSize=96&fontColor=ffffff&animation=fadeIn&fontAlignY=40&desc=Verified%20Portfolio%20Intelligence%20Agent&descAlignY=62&descSize=24" width="100%"/>

<a href="https://github.com/YOUR_USERNAME/Fintel">
  <img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=22&pause=1200&color=00C9A7&center=true&vCenter=true&width=860&lines=Stocks+move.+Fintel+investigates.;Every+claim+fact-checked+before+it+reaches+you.;Research+%E2%86%92+Verify+%E2%86%92+Qualify+%E2%86%92+Notify.;Your+portfolio+watchdog%2C+live+on+Telegram." alt="Typing animation" />
</a>

<br/>

<p>
  <img src="https://img.shields.io/badge/Python-3.13-3776AB?style=for-the-badge&logo=python&logoColor=white"/>
  <img src="https://img.shields.io/badge/LangGraph-Multi--Agent%20Orchestration-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white"/>
  <img src="https://img.shields.io/badge/FastAPI-Async%20Backend-009688?style=for-the-badge&logo=fastapi&logoColor=white"/>
  <img src="https://img.shields.io/badge/Telegram-Bot%20Interface-26A5E4?style=for-the-badge&logo=telegram&logoColor=white"/>
</p>

<p>
  <img src="https://img.shields.io/badge/MCP-Model%20Context%20Protocol-FF6B35?style=for-the-badge"/>
  <img src="https://img.shields.io/badge/OpenAI-LLM%20Agents-412991?style=for-the-badge&logo=openai&logoColor=white"/>
  <img src="https://img.shields.io/badge/Supabase-Postgres%20%2B%20pgvector-3ECF8E?style=for-the-badge&logo=supabase&logoColor=white"/>
  <img src="https://img.shields.io/badge/mem0-Long--Term%20Memory-8A2BE2?style=for-the-badge"/>
</p>

<p>
  <img src="https://img.shields.io/badge/Yahoo%20Finance-Market%20Data-6001D2?style=for-the-badge&logo=yahoo&logoColor=white"/>
  <img src="https://img.shields.io/badge/DuckDuckGo-Keyless%20Web%20Search-DE5833?style=for-the-badge&logo=duckduckgo&logoColor=white"/>
  <img src="https://img.shields.io/badge/APScheduler-Daily%20Cron-F5A623?style=for-the-badge"/>
  <img src="https://img.shields.io/badge/Docker-Compose%20Ready-2496ED?style=for-the-badge&logo=docker&logoColor=white"/>
</p>

<br/>

> ### 📈 *Most finance bots tell you a price moved. Fintel tells you **why** — then fact-checks itself before it speaks.*
> **Deterministic change detection · parallel research agents · claim-level verification with a critic loop · LLM-gated alerts · delivered to your Telegram**

<br/>

</div>

---

## 📌 Table of Contents

- [🌍 The Problem](#-the-problem)
- [✨ Feature Showcase](#-feature-showcase)
- [🧬 System Architecture](#-system-architecture)
- [📡 Pipeline Deep Dive](#-pipeline-deep-dive)
- [🔐 Trust by Design](#-trust-by-design)
- [💬 Telegram Experience](#-telegram-experience)
- [🔌 API Reference](#-api-reference)
- [💾 Data Model](#-data-model)
- [🧰 Tech Stack](#-tech-stack)
- [🚀 Getting Started](#-getting-started)
- [🔧 Tuning Knobs](#-tuning-knobs)
- [📦 Deployment](#-deployment)
- [🧱 Project Structure](#-project-structure)
- [🚧 Limitations and Roadmap](#-limitations-and-roadmap)
- [📜 Disclaimer](#-disclaimer)

---

<div align="center">

## ⚡ Fintel at a Glance

| 🕸️ **3** | 🔌 **2** | 🧠 **13** | 💬 **10** | 🚪 **7** | 🗄️ **5** |
|:---:|:---:|:---:|:---:|:---:|:---:|
| LangGraph<br/>pipelines | MCP<br/>servers | specialised<br/>LLM roles | Telegram<br/>commands | API<br/>endpoints | Postgres<br/>tables |

</div>

---

## 🌍 The Problem

Retail investors face four problems at once:

- 🔔 **Alert fatigue** — every price tick and every headline triggers a notification, so the important ones get ignored.
- 🎭 **Hallucination** — ask an LLM *"why did this stock fall?"* and you'll get a fluent, plausible, and sometimes completely invented answer: fake announcements, wrong numbers, made-up sources.
- 📡 **No reliable live data** — a plain LLM has a training cutoff and no built-in market feed. It can't consistently pull today's price, the latest headlines or fresh filings, so it quietly answers from stale memory while sounding current.
- 🧩 **Fragmented sources** — prices live in one place, news in another, analyst ratings and company announcements in a third. Piecing them together by hand, every day, for every holding, doesn't scale.

Finance is the worst place for a hallucination or a stale answer. A made-up "acquisition announcement" isn't a funny bug — it's a bad trade.

**Fintel is built around one rule: _nothing reaches your phone unless it has earned it._**

It watches your portfolio around the clock, decides **deterministically** whether something changed, asks an LLM **only** whether that change is worth investigating, runs a parallel research sweep, then puts every finding through an **independent verification agent with its own critic**. Only claims that survive — tagged ✅ *verified* or ⚠️ *unconfirmed* — are allowed into the alert.

> 🧪 *Fintel never recommends buying, selling, or holding. It reports what happened, shows its evidence, and says when it isn't sure.*

### 🆚 Why It's Different

| | 🤖 Typical Stock Bot | 🧠 Fintel |
|:---|:---|:---|
| **When does it alert?** | On every threshold cross | Only after change → materiality → research → verification → qualification |
| **Who decides "is 5% significant?"** | Often an LLM guess | Plain code. The LLM is told to *trust the supplied signal* |
| **Where do facts come from?** | The model's memory (stale, cutoff-bound) | Live data pulled on every run via MCP tools (Yahoo Finance + web search), and only supplied evidence is allowed in the answer |
| **What about unverifiable claims?** | Stated as fact | Labelled ⚠️ *Unconfirmed* — or dropped |
| **Who writes the final message?** | An LLM, freestyle | A deterministic template. Verified claims stay verified |
| **Does it remember you?** | No | Yes — per-user long-term memory via mem0 + pgvector |

---

## ✨ Feature Showcase

<div align="center">

| 🔮 Feature | ⚙️ How It Works | 🎯 Why It Matters |
|:---|:---|:---|
| **📡 Deterministic Monitoring Engine** | Diffs each ticker against its stored checkpoint (price, latest news URL, filing ID), computes price-change %, and checks user triggers — all in plain code | Cheap, auditable, and reproducible. The LLM never does arithmetic |
| **🚦 Materiality Filter Agent** | An LLM gatekeeper decides if a detected change deserves deep research, with explicit rules (e.g. *new news alone ≠ material*) | Stops expensive research from running on noise |
| **⚡ Parallel Research Fan-Out** | LangGraph `Send` API runs 5 data collectors concurrently — price, news, history, analyst ratings, company announcements | Fast, and each source is isolated and inspectable |
| **🧾 Evidence-Bound Synthesis** | Every finding must carry a `claim` **and** the exact `evidence` supporting it, with source, URL, status and confidence | The raw material for downstream fact-checking |
| **🔎 Claim-Level Verification** | Each finding is judged `supported` / `contradicted` / `insufficient` against its own evidence; open questions get fresh targeted web research | Hallucinations are caught *per claim*, not per report |
| **⚖️ Verification Critic Loop** | A critic decides if the verification is good enough; if not, the loop resets — capped at 3 iterations | Rigorous but bounded. No infinite research spirals |
| **🔔 LLM-Gated Notifications** | A summariser compresses context, a qualifier decides if the user should be pinged, a template drafts the alert | Quiet by default, loud only when it matters |
| **🎯 Custom Price Triggers** | `/set_trigger AAPL 250 above` — triggers are checked on every scan and force escalation when hit | Your own tripwires, on top of the automatic ones |
| **💬 Conversational Q&A** | `/ask Why did HDFC Bank fall today?` routes to stored context or a fresh research+verify run | Answers grounded in your portfolio, not generic chat |
| **🧠 Long-Term Memory** | mem0 stores Q&A history in pgvector; top-5 relevant memories are retrieved for each question | Fintel gets more useful the more you use it |
| **📸 Screenshot Portfolio Import** | Vision LLM reads a broker screenshot, resolves missing tickers via web search, adds the `.NS` suffix for Indian stocks | Onboard a whole portfolio with a single photo |
| **🧱 Telegram-Native UX** | Rich HTML alerts, source links, auto-batching under Telegram's 4096-char limit | Lives where you already are |

</div>

---

## 🧬 System Architecture

Fintel is a **layered, event-driven system**. Telegram is the face, FastAPI is the front door, LangGraph is the brain, MCP servers are the hands, and Supabase is the memory.

> **🎨 Diagram legend** — 🟣 LLM agent · 🟢 deterministic code · 🟠 data store / external service · 🔵 orchestration · 🔴 stop · ✅ delivered

### 🗺️ The Complete Workflow

<div align="center">

```mermaid
flowchart TB
    classDef llm fill:#6C5CE7,stroke:#A29BFE,color:#fff,stroke-width:2px
    classDef det fill:#00897B,stroke:#4DB6AC,color:#fff,stroke-width:2px
    classDef store fill:#F5A623,stroke:#FFD180,color:#1A1A2E,stroke-width:2px
    classDef orch fill:#0B3D91,stroke:#00C9A7,color:#fff,stroke-width:2px
    classDef edge fill:#26A5E4,stroke:#81D4FA,color:#fff,stroke-width:2px

    subgraph L1["📱 INTERFACE LAYER"]
        direction LR
        USER(["👤 Investor"]) <--> BOT["🤖 Telegram Bot<br/>python-telegram-bot"]
    end

    subgraph L2["🚪 API LAYER · FastAPI"]
        direction LR
        E1["POST /telegram/webhook"]
        E2["POST /upload"]
        E3["POST /ask"]
        E4["POST /process"]
        E5["POST /run-scheduler"]
    end

    subgraph L3["⏰ AUTOMATION"]
        CRON["APScheduler<br/>daily 12:00 IST<br/>run_fintel"]
    end

    subgraph L4["🧠 INTELLIGENCE CORE · LangGraph main_workflow"]
        direction LR
        MON["📡 Monitoring<br/>Engine"] --> RES["🔬 Research<br/>Agent"] --> VER["🔎 Verification<br/>Agent"] --> NOTI["🔔 Notification<br/>Engine"]
    end

    QNA["💬 Q&A Agent<br/>context-aware answers"]
    VISION["📸 Portfolio Vision<br/>Importer"]

    subgraph L5["🔌 TOOLS · MCP over stdio"]
        direction LR
        YF["💹 Yahoo Finance MCP<br/>price · news · analysts · history"]
        WS["🌐 WebSense MCP<br/>DuckDuckGo search + page scrape"]
    end

    subgraph L6["💾 PERSISTENCE · Supabase"]
        direction LR
        PG[("🐘 PostgreSQL<br/>users · watched_stocks · triggers<br/>ticker_state · verified_events")]
        VEC[("🧬 pgvector<br/>mem0 memories")]
    end

    OAI{{"✨ OpenAI models"}}

    BOT -- "webhook updates" --> E1
    BOT -- "photo" --> E2
    BOT -- "question" --> E3
    E2 --> VISION
    E3 --> QNA
    E4 --> MON
    E5 -.-> CRON
    CRON --> MON
    NOTI -- "📨 alerts" --> BOT

    QNA --> RES
    QNA --> VER
    QNA <--> VEC
    QNA --> PG
    VISION --> PG
    MON <--> PG

    MON --> YF
    RES --> YF
    RES --> WS
    VER --> WS
    VISION --> WS

    MON -.-> OAI
    RES -.-> OAI
    VER -.-> OAI
    NOTI -.-> OAI
    QNA -.-> OAI
    VISION -.-> OAI

    class BOT,E1,E2,E3,E4,E5 edge
    class CRON,MON det
    class RES,VER,NOTI,QNA,VISION orch
    class YF,WS,PG,VEC store
    class OAI llm
```

</div>

### 🌅 A Day in the Life of One Alert

<div align="center">

```mermaid
sequenceDiagram
    autonumber
    participant CR as ⏰ Scheduler
    participant PU as 👤 process_user
    participant MN as 📡 Monitor
    participant DB as 🗄️ Supabase
    participant YF as 💹 Yahoo MCP
    participant RS as 🔬 Research
    participant VF as 🔎 Verifier
    participant LM as 🧠 LLM
    participant TG as 📱 Telegram

    CR->>PU: 12:00 IST, run for every user
    loop each stock in the watchlist
        PU->>MN: fintel.ainvoke(user_id, ticker)
        MN->>DB: load ticker_state checkpoint
        MN->>YF: current price + latest news
        MN->>MN: diff state, compute change %, check user triggers
        MN->>LM: materiality filter
        alt not material
            LM-->>PU: stop, stay silent
        else material
            par 5 parallel collectors
                RS->>YF: price, history, news, analyst
            and
                RS->>RS: company announcements via web search
            end
            RS->>LM: synthesise findings with evidence
            VF->>LM: verify each claim against its evidence
            VF->>VF: web research on open questions
            VF->>LM: critic reviews, loop up to 3 times
            LM->>LM: summarise, then qualify
            alt should_notify
                LM-->>PU: deterministic HTML alert
            end
        end
    end
    PU->>TG: batched messages under 4096 chars
    TG-->>TG: 🔔 buzz
```

</div>

**Key design choice:** the pipeline is a *funnel*. Each stage is cheaper and more deterministic than the next, and each one can end the run early. Most tickers on most days exit at stage one, costing almost nothing.

---

## 📡 Pipeline Deep Dive

Every box below is a real LangGraph node or function in the codebase. Click through the stages in the order a ticker travels.

### 🔗 Stage 0 — The Master Graph (`fintel/main_workflow.py`)

The top-level state machine that stitches everything together. It compiles to a single graph, `fintel`, invoked once per `(user, ticker)` pair.

<div align="center">

```mermaid
flowchart TD
    classDef llm fill:#6C5CE7,stroke:#A29BFE,color:#fff,stroke-width:2px
    classDef det fill:#00897B,stroke:#4DB6AC,color:#fff,stroke-width:2px
    classDef orch fill:#0B3D91,stroke:#00C9A7,color:#fff,stroke-width:2px
    classDef stop fill:#E74C3C,stroke:#FF8A80,color:#fff,stroke-width:2px
    classDef ok fill:#2ECC71,stroke:#A5D6A7,color:#fff,stroke-width:2px

    S(["▶️ START<br/>user_id + ticker"]) --> TP["📡 ticker_processing<br/>state diff · signals · materiality"]
    TP --> R1{"research_needed?"}
    R1 -- "no" --> E1(["⏹️ END<br/>quiet day"])
    R1 -- "yes" --> RA["🔬 research_agent<br/>sub-graph"]
    RA --> VA["🔎 verification_agent<br/>sub-graph"]
    VA --> OC["🧩 output_combiner<br/>research + verification + signals"]
    OC --> SU["🗜️ summariser<br/>max 3 key claims"]
    SU --> NQ{"🎚️ notification_qualifier<br/>should_notify?"}
    NQ -- "false" --> E2(["🔕 END<br/>not worth a ping"])
    NQ -- "true" --> FD["✍️ final_drafter<br/>deterministic HTML template"]
    FD --> E3(["📨 telegram_message_final"])

    class TP,OC,FD det
    class RA,VA,SU,NQ llm
    class E1,E2 stop
    class E3 ok
```

</div>

---

### 📡 Stage 1 — Monitoring Engine (`fintel/monitoring/monitor.py`)

The cheapest and most important stage. It answers: **"did anything change, and is it worth waking up the research team?"** Only the last step involves an LLM.

<div align="center">

```mermaid
flowchart TD
    classDef llm fill:#6C5CE7,stroke:#A29BFE,color:#fff,stroke-width:2px
    classDef det fill:#00897B,stroke:#4DB6AC,color:#fff,stroke-width:2px
    classDef store fill:#F5A623,stroke:#FFD180,color:#1A1A2E,stroke-width:2px
    classDef stop fill:#E74C3C,stroke:#FF8A80,color:#fff,stroke-width:2px
    classDef ok fill:#2ECC71,stroke:#A5D6A7,color:#fff,stroke-width:2px

    A(["process_ticker"]) --> B[("📂 Load old checkpoint<br/>ticker_state")]
    B --> C["💹 Fetch live state<br/>Yahoo Finance MCP<br/>price · newest article URL"]
    C --> D{"checkpoint exists?"}
    D -- "no, first sight" --> E["🌱 Baseline it<br/>upsert state"] --> F(["return research = False"])
    D -- "yes" --> G["🔍 detect_changes<br/>price · news · filing"]
    G --> H["🎯 check_price_triggers<br/>user above / below rules"]
    H --> I["🧮 price_change_pct<br/>abs of delta over old price × 100<br/>significant if ≥ 5%"]
    I --> J{"any change<br/>OR trigger hit?"}
    J -- "no" --> K[("💾 Update checkpoint")]
    J -- "yes" --> L["🧾 create_event<br/>old · new · changes · signals"]
    L --> M["🚦 Materiality Filter Agent"]
    M --> N{"material?"}
    N -- "no" --> K
    N -- "yes" --> O["research = True"] --> K
    K --> P(["return research flag + deterministic_signals"])

    class B,K store
    class C,E,G,H,I,L,O det
    class M llm
    class F,P ok
```

</div>

#### 🚦 Materiality Rules

The Materiality Filter is deliberately **a filter, not a researcher**. It never opens articles, never infers causes, and never recalculates the price threshold — it trusts the deterministic signals.

| 📥 Signal combination | 🎯 Decision | 💡 Reasoning |
|:---|:---:|:---|
| Nothing changed | ❌ not material | No meaningful signal |
| `price_significant = true` | ✅ material | Code already proved it crossed the threshold |
| User trigger satisfied | ✅ material | A user-configured condition was met |
| New filing / announcement | ✅ material | Worth investigating — importance is the Research Agent's job |
| New news **only** | ❌ not material | A new URL says nothing about *content* — cannot be judged blind |
| Price significant **+** news changed | ✅ material (high confidence) | Multiple independent signals agree |

---

### 🔬 Stage 2 — Research Agent (`fintel/research_agent/`)

Fans out to **five collectors in parallel** using LangGraph's `Send` API, merges the results, then hands everything to a synthesis LLM that is forbidden from using outside knowledge.

<div align="center">

```mermaid
flowchart LR
    classDef llm fill:#6C5CE7,stroke:#A29BFE,color:#fff,stroke-width:2px
    classDef det fill:#00897B,stroke:#4DB6AC,color:#fff,stroke-width:2px
    classDef orch fill:#0B3D91,stroke:#00C9A7,color:#fff,stroke-width:2px
    classDef ok fill:#2ECC71,stroke:#A5D6A7,color:#fff,stroke-width:2px

    S(["▶️ START<br/>ticker"]) --> FO{{"⚡ fan_out_node<br/>LangGraph Send API"}}

    FO --> A["💹 stock<br/>price snapshot · 52w range<br/>market cap · sector"]
    FO --> B["📰 news<br/>latest 5 articles"]
    FO --> C["📈 price_hist<br/>OHLCV history"]
    FO --> D["🎯 analyst<br/>recommendations"]
    FO --> E["🏢 company_news<br/>web search → LLM evidence cleaner"]

    A --> M
    B --> M
    C --> M
    D --> M
    E --> M

    M["🔗 merge<br/>fan-in"] --> R["🧠 research synthesis<br/>evidence-only LLM"]
    R --> O(["📋 final_report JSON"])

    class FO,M orch
    class A,B,C,D det
    class E,R llm
    class O ok
```

</div>

#### 🧾 The Research Contract

The synthesis prompt enforces a strict, machine-checkable output so the next stage can verify it:

```jsonc
{
  "ticker": "…",
  "summary": "≤ 3 sentences",
  "findings": [                       // max 5
    {
      "claim":      "precise factual statement",
      "evidence":   "the specific supplied data that supports it",
      "type":       "price | company | news | analyst",
      "source":     "where the evidence came from",
      "url":        "supplied URL or null — never invented",
      "status":     "data | official | reported",
      "confidence": "high | medium | low"
    }
  ],
  "hypotheses":       ["max 2, one sentence each — clearly not facts"],
  "analyst_view":     "formal rating / target changes only, or null",
  "claims_to_verify": ["max 4, ranked by importance"],
  "data_gaps":        ["max 3, under 12 words each"]
}
```

> 🧷 **Source hierarchy baked into the prompt:** official filings → reputable news → analyst commentary. Correlation is never allowed to masquerade as causation — the model must say *"coincided with"*, not *"caused"*.

---

### 🔎 Stage 3 — Verification Agent (`fintel/verification_agent/`)

The heart of Fintel. Two verification streams run **in parallel**, merge, and are judged by a **critic**. If the critic is unhappy, the graph resets and tries again — up to 3 times.

<div align="center">

```mermaid
flowchart TD
    classDef llm fill:#6C5CE7,stroke:#A29BFE,color:#fff,stroke-width:2px
    classDef det fill:#00897B,stroke:#4DB6AC,color:#fff,stroke-width:2px
    classDef orch fill:#0B3D91,stroke:#00C9A7,color:#fff,stroke-width:2px
    classDef stop fill:#E74C3C,stroke:#FF8A80,color:#fff,stroke-width:2px
    classDef ok fill:#2ECC71,stroke:#A5D6A7,color:#fff,stroke-width:2px
    classDef warn fill:#F39C12,stroke:#FFE082,color:#fff,stroke-width:2px

    S(["▶️ START<br/>research_output · iterations = 0"]) --> X["🧾 extract_task<br/>claims_to_verify → tasks"]
    X --> FO{{"⚡ fan_out"}}

    subgraph STA["🅰️ Stream A — Check what we already claimed"]
        A["🔎 assess_finding<br/>verify_claim for each finding<br/>vs its OWN evidence"]
    end

    subgraph STB["🅱️ Stream B — Investigate what we don't know"]
        T["🌐 targeted_research<br/>web search per open claim"] --> EF["🧪 extract_finding<br/>evidence extraction → verify_claim"]
    end

    FO --> A
    FO --> T
    A --> MG["🔗 merge_node<br/>verified_findings = A + B"]
    EF --> MG
    MG --> CR{"⚖️ critic_node<br/>satisfactory?"}

    CR -- "✅ yes" --> OK(["✔️ verified_findings"])
    CR -- "❌ no · iterations under 3" --> RS["♻️ reset_node<br/>clear buffers · iterations + 1"]
    RS --> X
    CR -- "⛔ iterations at 3" --> BE(["⚠️ finalize best-effort<br/>status = not_satisfactory"])

    class X,RS,MG,FO orch
    class A,EF,CR llm
    class T det
    class OK ok
    class BE warn
```

</div>

#### 🧪 How a Single Claim Is Judged

<div align="center">

```mermaid
flowchart LR
    classDef llm fill:#6C5CE7,stroke:#A29BFE,color:#fff,stroke-width:2px
    classDef ok fill:#2ECC71,stroke:#A5D6A7,color:#fff
    classDef stop fill:#E74C3C,stroke:#FF8A80,color:#fff
    classDef warn fill:#F39C12,stroke:#FFE082,color:#fff

    CL["📌 Claim"] --> VC
    EV["🧾 Evidence"] --> VC
    VC["🧪 verify_claim<br/>evidence-only judge<br/>checks numbers · dates · names"]
    VC --> S1["✅ supported<br/>evidence directly backs it"]
    VC --> S2["❌ contradicted<br/>evidence directly opposes it"]
    VC --> S3["❓ insufficient<br/>cannot be established"]
    S1 --> CF["🎚️ confidence<br/>high · medium · low"]
    S2 --> CF
    S3 --> CF

    class VC llm
    class S1 ok
    class S2 stop
    class S3 warn
```

</div>

#### ⚖️ The Critic's Philosophy

The critic is intentionally **lenient by default**. Its prompt says: *assume verification is done unless a genuine blocker would make the final output materially misleading.*

| ✅ Critic accepts | ⛔ Critic escalates |
|:---|:---|
| Minor gaps and partial sourcing | A **central** claim that is both important *and* unsupported |
| An `insufficient` tag on a secondary claim | A conflict on a claim large enough to mislead the final output |
| Peripheral conflicts, left noted but unresolved | *(and only the top 1–2 such claims, ever)* |

This avoids the classic agent failure mode — endlessly "researching just a bit more." Combined with the hard cap of 3 iterations, the loop is **rigorous but bounded**.

---

### 🔔 Stage 4 — Notification Engine (`fintel/notification_engine/`)

Turns a verified research dossier into a message a human actually wants to read — or into **silence**.

<div align="center">

```mermaid
flowchart LR
    classDef llm fill:#6C5CE7,stroke:#A29BFE,color:#fff,stroke-width:2px
    classDef det fill:#00897B,stroke:#4DB6AC,color:#fff,stroke-width:2px
    classDef stop fill:#E74C3C,stroke:#FF8A80,color:#fff,stroke-width:2px
    classDef ok fill:#2ECC71,stroke:#A5D6A7,color:#fff,stroke-width:2px

    CO["🧩 combined_output<br/>research · verification · signals"] --> SM
    SM["🗜️ Context Summariser<br/>• scope triggers to THIS user<br/>• keep 4 price fields verbatim<br/>• top 3 material claims<br/>• 1 source per claim"] --> Q
    Q{"🎚️ Notification Qualifier<br/>worth a ping?"}
    Q -- "false" --> X(["🔕 Silent"])
    Q -- "true" --> D["✍️ Telegram Formatter<br/>HTML · 🟢📈 / 🔴📉<br/>✅ verified · ⚠️ unconfirmed"]
    D --> P["📦 per-user message pool"]
    P --> B["🧱 combine_telegram_messages<br/>split at 4096 chars"]
    B --> SEND(["📨 bot.send_message<br/>parse_mode = HTML"])

    class SM,Q llm
    class D,P,B det
    class X stop
    class SEND ok
```

</div>

**Formatter rules** — the final text is *not* LLM-written; it's rendered from a template so verification labels can't be softened:

- ✅ Up to **2 verified claims** shown, each with a clickable source link
- ⚠️ Claims tagged `unverified` / `insufficient` appear **only** as *italic "Unconfirmed"* lines
- ➕ Extra verified claims collapse to *"+N more verified updates — ask me for details"*
- 🛡️ Every dynamic string is HTML-escaped before it hits Telegram

---

### 💬 Stage 5 — Conversational Q&A (`fintel/qna_agent/`)

Ask anything about your portfolio. Fintel decides whether the answer is already in your stored context or needs a **fresh, verified research run**.

<div align="center">

```mermaid
flowchart TD
    classDef llm fill:#6C5CE7,stroke:#A29BFE,color:#fff,stroke-width:2px
    classDef det fill:#00897B,stroke:#4DB6AC,color:#fff,stroke-width:2px
    classDef store fill:#F5A623,stroke:#FFD180,color:#1A1A2E,stroke-width:2px
    classDef orch fill:#0B3D91,stroke:#00C9A7,color:#fff,stroke-width:2px
    classDef ok fill:#2ECC71,stroke:#A5D6A7,color:#fff,stroke-width:2px

    Q(["💬 /ask question"]) --> CTX["📚 retrieve_context<br/>holdings · active triggers<br/>ticker states · top 5 memories"]
    CTX --> ID["🎯 identify_ticker<br/>only from the user's own stocks"]
    ID --> NR{"🧭 needs_research<br/>AND ticker found?"}

    NR -- "no · prices, triggers, holdings" --> ANS
    NR -- "yes · why, news, market conditions" --> R["🔬 Research Agent"]
    R --> V["🔎 Verification Agent"]
    V --> EN["➕ add research + verified findings to context"]
    EN --> ANS

    ANS["💡 Grounded Answer<br/>context is the source of truth<br/>says so when unsure"] --> MEM[("🧠 add_memory<br/>mem0 → pgvector")]
    MEM --> OUT(["📨 Telegram reply"])

    class CTX,EN det
    class ID,NR,ANS llm
    class R,V orch
    class MEM store
    class OUT ok
```

</div>

<div align="center">

```mermaid
sequenceDiagram
    autonumber
    actor U as 👤 You
    participant B as 🤖 Bot
    participant A as 🚪 FastAPI /ask
    participant Q as 💬 QnA
    participant M as 🧠 mem0
    participant R as 🔬 Research + 🔎 Verify

    U->>B: /ask Why did HDFC Bank fall today?
    B-->>U: 🔎 Researching... I will send the answer when ready
    B->>A: POST /ask (background task, 600s timeout)
    A->>Q: qna(user_id, question)
    Q->>M: search top 5 memories
    Q->>Q: identify ticker, decide if research needed
    opt fresh research required
        Q->>R: research, then verify
        R-->>Q: verified findings
    end
    Q-->>A: grounded answer
    A->>M: add_memory(question, answer)
    A-->>B: answer JSON
    B-->>U: 🧠 Fintel Research
```

</div>

---

### 📸 Stage 6 — Screenshot Portfolio Import (`fintel/image_handler/`)

Send a photo of your broker app; Fintel builds your watchlist.

<div align="center">

```mermaid
flowchart LR
    classDef llm fill:#6C5CE7,stroke:#A29BFE,color:#fff,stroke-width:2px
    classDef det fill:#00897B,stroke:#4DB6AC,color:#fff,stroke-width:2px
    classDef store fill:#F5A623,stroke:#FFD180,color:#1A1A2E,stroke-width:2px
    classDef ok fill:#2ECC71,stroke:#A5D6A7,color:#fff,stroke-width:2px

    P(["📸 Screenshot<br/>sent in Telegram"]) --> B["🤖 receive_portfolio<br/>largest photo size"]
    B --> U["🚪 POST /upload"]
    U --> V["👁️ Vision LLM<br/>company · ticker · country · exchange<br/>never invents a ticker"]
    V --> L{"ticker<br/>visible?"}
    L -- "no" --> W["🌐 resolve_ticker<br/>web search → LLM extraction<br/>Yahoo ticker or null"]
    L -- "yes" --> N
    W --> N["🏷️ normalise_stocks<br/>India → append .NS"]
    N --> DB[("🗄️ watched_stocks")]
    DB --> OK(["✅ Portfolio processed<br/>N stocks found"])

    class V,W llm
    class B,U,N det
    class DB store
    class OK ok
```

</div>

---

### 🔄 Bonus — A Ticker's Life Cycle

<div align="center">

```mermaid
stateDiagram-v2
    direction LR
    [*] --> Unseen: added to a watchlist
    Unseen --> Baselined: first scan stores price and news URL
    Baselined --> Quiet: no material change
    Baselined --> Escalated: material change or trigger hit
    Escalated --> Researching: materiality approved
    Researching --> Verifying: findings with evidence
    Verifying --> Qualified: critic satisfied or retries exhausted
    Qualified --> Alerted: should_notify = true
    Qualified --> Quiet: should_notify = false
    Alerted --> Baselined: checkpoint refreshed
    Quiet --> Baselined: checkpoint refreshed
```

</div>

> 💡 **Efficiency note:** `ticker_state` is keyed by *ticker*, not by user. If 50 users hold the same stock, its checkpoint is a shared record — and user-specific triggers are filtered back down to each individual at the summarising step.

---

## 🔐 Trust by Design

Fintel doesn't hope the LLM behaves — it **architects around misbehaviour**.

<div align="center">

```mermaid
flowchart TB
    classDef l1 fill:#00897B,stroke:#4DB6AC,color:#fff,stroke-width:2px
    classDef l2 fill:#0B3D91,stroke:#00C9A7,color:#fff,stroke-width:2px
    classDef l3 fill:#6C5CE7,stroke:#A29BFE,color:#fff,stroke-width:2px
    classDef l4 fill:#8E44AD,stroke:#CE93D8,color:#fff,stroke-width:2px
    classDef l5 fill:#2ECC71,stroke:#A5D6A7,color:#fff,stroke-width:2px

    N["🌊 RAW MARKET NOISE<br/>every tick · every headline · every web page"]
    N --> A["⚙️ LAYER 1 · Deterministic Gates<br/>state diff · 5% threshold · user triggers<br/>no LLM involved"]
    A --> B["🚦 LAYER 2 · Materiality Filter<br/>escalate only on strong signals"]
    B --> C["🧾 LAYER 3 · Evidence-Bound Research<br/>every claim must carry its evidence"]
    C --> D["🔎 LAYER 4 · Claim Verification + Critic<br/>supported · contradicted · insufficient"]
    D --> E["🎚️ LAYER 5 · Notification Qualifier<br/>is it worth interrupting a human?"]
    E --> F["✅ ALERT<br/>deterministic template · source links · honest labels"]

    class A l1
    class B l2
    class C l3
    class D l4
    class E,F l5
```

</div>

### 🛡️ Guardrails Baked Into Every Prompt

| 🧱 Guardrail | 📍 Where | 🎯 What it prevents |
|:---|:---|:---|
| **Code decides significance, not the LLM** | `monitor.py` | LLMs mis-judging "is 0.08% a big move?" |
| **"Use ONLY supplied evidence"** | Research, Verifier, Extractor, Cleaner | Facts filled in from model memory |
| **Claim ⟷ Evidence pairing** | Research contract | Unfalsifiable assertions |
| **No causation without explicit support** | Research, Verifier, Materiality | *"Stock fell because of X"* from mere timing |
| **Never invent URLs** | Research, Summariser | Fabricated citations |
| **Source hierarchy** | Research | Treating pundit commentary as filings |
| **One source per claim** | Summariser | Concatenated, unverifiable link soup |
| **Price fields copied verbatim, never recalculated** | Summariser, Qualifier | The LLM silently editing the numbers |
| **Status labels can't be upgraded** | Summariser, Qualifier | `insufficient` quietly becoming `verified` |
| **No buy / sell / hold advice** | Every decision agent | Fintel becoming an unlicensed advisor |
| **Ticker must be from the user's list** | Q&A | Hallucinated tickers |
| **Hard retry cap = 3** | Verification graph | Infinite research loops |
| **HTML escaping on all dynamic text** | Formatter | Broken or injected Telegram markup |

---

## 💬 Telegram Experience

<div align="center">

```mermaid
mindmap
  root((🤖 Fintel Bot))
    📊 Portfolio
      /add ticker
      /remove ticker
      /list
    🔔 Price Triggers
      /set_trigger ticker price above-or-below
      /list_triggers
      /delete_trigger id
    🧠 Research
      /ask question
    📸 Import
      /upload
      send a screenshot
    ℹ️ Meta
      /start
      /help
```

</div>

| Command | Example | What happens |
|:---|:---|:---|
| `/start` | `/start` | Creates your account (first time) or welcomes you back |
| `/add <ticker>` | `/add AAPL` | Adds a stock to your watchlist |
| `/remove <ticker>` | `/remove AAPL` | Removes it |
| `/list` | `/list` | Shows everything you're tracking |
| `/set_trigger` | `/set_trigger AAPL 250 above` | Alerts when price crosses your line (`above` / `below`) |
| `/list_triggers` | `/list_triggers` | Shows active triggers with their IDs |
| `/delete_trigger <id>` | `/delete_trigger 3f2a…` | Disables a trigger |
| `/ask <question>` | `/ask Why did HDFC Bank fall today?` | Runs context lookup or full research + verification |
| `/upload` + 📸 | *send a screenshot* | Vision-extracts and adds every holding |
| `/help` | `/help` | Lists commands |

### 📨 What an Alert Looks Like

> *Illustrative example — values are made up.*

```text
🔔 HDFCBANK.NS — Portfolio Alert

🔴📉 ₹1,432.10 (-5.40%)
Previous: ₹1,513.85

✅ The bank reported a quarterly provisions increase
   📄 Exchange filing

✅ Brokerages revised their price targets after the update
   📄 Reuters

⚠️ Unconfirmed: Management commentary on margin outlook

Significant price move with verified company-level developments.
```

Every ✅ is a claim that survived verification, with a source you can click. Every ⚠️ is Fintel being honest that it couldn't confirm something.

---

## 🔌 API Reference

Interactive docs live at **`/docs`** (Swagger UI) once the server is running.

<div align="center">

| Method | Endpoint | Purpose |
|:---:|:---|:---|
| `GET` | `/` | Welcome message |
| `GET` `HEAD` | `/health` | Liveness probe |
| `POST` | `/process` | Run the full pipeline for one user on demand |
| `POST` | `/upload` | Portfolio screenshot → watchlist |
| `POST` | `/ask` | Ask a question, get a grounded answer |
| `POST` | `/telegram/webhook` | Receives Telegram updates |
| `POST` | `/run-scheduler` | Kicks off the daily scan as a background task |

</div>

<details>
<summary><b>📖 Request / response examples</b></summary>

<br/>

**`POST /process`** — run the whole pipeline for a user now

```bash
curl -X POST http://localhost:8000/process \
  -H "Content-Type: application/json" \
  -d '{"user_id": "<user-uuid>"}'
```

```json
{
  "user_id": "<user-uuid>",
  "messages": ["🔔 <b>AAPL</b> — Portfolio Alert ..."],
  "combined_message": ["…batched, ≤ 4096 chars each…"]
}
```

**`POST /ask`**

```bash
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"user_id": "<user-uuid>", "question": "Why did AAPL move today?"}'
```

```json
{
  "user_id": "<user-uuid>",
  "query": "Why did AAPL move today?",
  "answer": "…"
}
```

**`POST /upload`** — multipart form

```bash
curl -X POST http://localhost:8000/upload \
  -F "telegram_id=123456789" \
  -F "file=@portfolio.png"
```

```json
{
  "user_id": "<user-uuid>",
  "stocks": [
    { "company": "Infosys", "ticker": "INFY.NS", "country": "India", "exchange": "NSE" }
  ]
}
```

**`POST /run-scheduler`** — handy for an external cron

```bash
curl -X POST http://localhost:8000/run-scheduler
# {"status": "started!"}
```

</details>

---

## 💾 Data Model

<div align="center">

```mermaid
erDiagram
    USERS ||--o{ WATCHED_STOCKS : "watches"
    USERS ||--o{ TRIGGERS : "sets"
    WATCHED_STOCKS }o--|| TICKER_STATE : "checkpoint of"
    TICKER_STATE ||--o{ VERIFIED_EVENTS : "history of"

    USERS {
        uuid id PK
        bigint telegram_id UK
        timestamptz created_at
    }
    WATCHED_STOCKS {
        uuid id PK
        uuid user_id FK
        varchar ticker
        timestamptz added_at
    }
    TRIGGERS {
        uuid id PK
        uuid user_id FK
        varchar ticker
        numeric trigger_price
        varchar condition
        boolean active
        timestamptz created_at
    }
    TICKER_STATE {
        varchar ticker PK
        numeric last_price
        varchar last_news_id
        varchar last_filing_id
        timestamptz last_checked_at
    }
    VERIFIED_EVENTS {
        uuid id PK
        varchar ticker
        varchar event_type
        jsonb content
        varchar source
        varchar verification_status
        timestamptz created_at
    }
```

</div>

Long-term conversational memory lives separately in a **pgvector** collection (`fintel_memories`, 1536-dim, HNSW index) managed by **mem0**.

<details>
<summary><b>🗄️ Full SQL schema (copy-paste into the Supabase SQL editor)</b></summary>

```sql
-- pgvector is required for mem0's long-term memory
create extension if not exists vector;

create table if not exists users (
  id          uuid primary key default gen_random_uuid(),
  telegram_id bigint unique,
  created_at  timestamptz default now()
);

create table if not exists watched_stocks (
  id       uuid primary key default gen_random_uuid(),
  user_id  uuid references users(id),
  ticker   varchar(100),
  added_at timestamptz default now()
);

create table if not exists triggers (
  id            uuid primary key default gen_random_uuid(),
  user_id       uuid references users(id),
  ticker        varchar(100),
  trigger_price numeric,
  condition     varchar(200),
  active        boolean,
  created_at    timestamptz default now()
);

create table if not exists ticker_state (
  ticker          varchar(100) primary key,
  last_price      numeric,
  last_news_id    varchar(100),
  last_filing_id  varchar(100),
  last_checked_at timestamptz
);

create table if not exists verified_events (
  id                  uuid primary key default gen_random_uuid(),
  ticker              varchar(100),
  event_type          varchar(100),
  content             jsonb,
  source              varchar(100),
  verification_status varchar(100),
  created_at          timestamptz default now()
);
```

> 💡 The project's source lists `id uuid primary key` for three tables; adding `default gen_random_uuid()` lets Postgres generate IDs for you on insert.

</details>

---

## 🧰 Tech Stack

<div align="center">

| Layer | Technology |
|:---:|:---|
| 🕸️ **Agent Orchestration** | LangGraph (`StateGraph`, `Send` fan-out, conditional edges) · LangChain |
| 🧠 **LLMs** | OpenAI via `langchain-openai` (decision, research, verification agents) · OpenAI vision (portfolio OCR) |
| 🔌 **Tool Protocol** | Model Context Protocol via `fastmcp` — two bundled stdio MCP servers |
| 💹 **Market Data** | Yahoo Finance MCP (`yfinance`) — prices, history, news, analyst recommendations |
| 🌐 **Web Research** | WebSense MCP — DuckDuckGo search + page scraping (`ddgs`, `aiohttp`, `beautifulsoup4`), no API key |
| 🧬 **Long-Term Memory** | mem0 (`mem0ai`) · `text-embedding-3-small` · pgvector (HNSW) |
| 🗄️ **Database** | Supabase (PostgreSQL) |
| 🚪 **API** | FastAPI · Uvicorn · Pydantic |
| 📱 **Interface** | `python-telegram-bot` (webhook mode) |
| ⏰ **Scheduling** | APScheduler (`AsyncIOScheduler`, Asia/Kolkata) |
| 🌐 **HTTP** | `httpx` (bot ⟷ API) |
| 🖼️ **Imaging** | Pillow |
| 🐳 **Containers** | Docker · Docker Compose |
| 🧪 **Debugging** | LangGraph Studio (`langgraph.json` exposes `research_agent` and `verification_agent`) |

</div>

---

## 🚀 Getting Started

### ✅ Prerequisites

| Requirement | Purpose |
|:---|:---|
| 🐍 Python **3.13** *(or Docker)* | Runtime |
| 🔑 OpenAI API key | All LLM agents, vision, embeddings |
| 🗄️ [Supabase](https://supabase.com) project | Postgres + pgvector |
| 🤖 Telegram bot token from [@BotFather](https://t.me/BotFather) | The user interface |
| 🔎 Tavily API keys *(see env vars)* | Wired into the research and verification agents |
| 🌍 A public HTTPS URL *(prod)* or [ngrok](https://ngrok.com) *(dev)* | Telegram webhook |

### 1️⃣ Clone

```bash
git clone https://github.com/YOUR_USERNAME/Fintel.git
cd Fintel
```

### 2️⃣ Configure the Environment

Create a `.env` file in the project root:

```env
# 🧠 LLMs
OPENAI_API_KEY=sk-...

# 🗄️ Supabase
SUPABASE_URL=https://xxxx.supabase.co
SUPABASE_KEY=eyJ...
SUPABASE_DB_URL=postgresql://postgres:<password>@db.xxxx.supabase.co:5432/postgres   # used by mem0 / pgvector

# 📱 Telegram
TELEGRAM_BOT_TOKEN=123456:ABC...
TELEGRAM_WEBHOOK_URL=https://your-domain.com/telegram/webhook   # optional; auto-registered on startup
FASTAPI_URL=http://localhost:8000                               # how the bot reaches the API

# 🔎 Search
TAVILY_API_KEY1=tvly-...   # research agent
TAVILY_API_KEY2=tvly-...   # verification agent
```

> 🔒 `.env` is git-ignored. Never commit it.

### 3️⃣ Create the Database

Run the [SQL schema above](#-data-model) in the Supabase SQL editor.

### 4️⃣ Run It

<details open>
<summary><b>🐳 Option A — Docker Compose (recommended)</b></summary>

```bash
docker compose up --build
```

Starts two services from one image:

| Service | Command | Role |
|:---|:---|:---|
| `api` | `uvicorn app:app --host 0.0.0.0 --port 8000` | FastAPI + Telegram bot |
| `scheduler` | `python3 scheduler.py` | Daily 12:00 IST scan |

</details>

<details>
<summary><b>🐍 Option B — Local Python</b></summary>

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# terminal 1 — API + bot
uvicorn app:app --reload --port 8000

# terminal 2 — daily scheduler
python scheduler.py
```

For local webhooks, expose the API with a tunnel and set the URL:

```bash
ngrok http 8000
# then: TELEGRAM_WEBHOOK_URL=https://<id>.ngrok-free.app/telegram/webhook
```

</details>

### 5️⃣ Say Hello 👋

Open your bot in Telegram and send:

```text
/start
/add AAPL
/set_trigger AAPL 250 above
/ask What's the latest on AAPL?
```

### 🧪 Try the Pipeline Without Waiting for Noon

```bash
# run the full scan for every user, in the background
curl -X POST http://localhost:8000/run-scheduler

# or run it for one user and see the output immediately
curl -X POST http://localhost:8000/process \
  -H "Content-Type: application/json" -d '{"user_id": "<user-uuid>"}'
```

### 🔬 Debug the Agents Visually with LangGraph Studio

```bash
pip install -U "langgraph-cli[inmem]"
langgraph dev
```

`langgraph.json` registers two inspectable graphs — **`research_agent`** and **`verification_agent`** — so you can watch the parallel fan-out and the critic loop step by step.

---

## 🔧 Tuning Knobs

<div align="center">

| ⚙️ Setting | 📍 Location | 🎚️ Default | 📝 Effect |
|:---|:---|:---:|:---|
| `PRICE_THRESHOLD` | `monitoring/monitor.py` | **5 %** | Move size that counts as significant |
| Scan schedule | `scheduler.py` | **12:00 IST** | Daily cron (`Asia/Kolkata`) |
| Verification retries | `verification_agent/workflow.py` | **3** | Max critic-driven loops |
| Findings cap | Research prompt | **5** | Max findings per report |
| Claims to verify cap | Research prompt | **4** | Open questions sent for fact-checking |
| News depth | `research_agent/finance_mcp.py` | **5** | Articles pulled per ticker |
| Web search depth | `web_search/search_tool.py` | **5** | Results per query |
| Key claims in summary | Summariser prompt | **3** | Claims passed to the qualifier |
| Claims shown in alert | `MAX_CLAIMS_IN_MESSAGE` | **2** | Verified claims per alert |
| Telegram batch size | `TELEGRAM_MAX_LEN` | **4096** | Characters per message |
| Memory recall | `memory_manager.py` | **top 5** | Memories retrieved per question |
| `/ask` timeout | `telegram_bot/bot.py` | **600 s** | Max wait for a research answer |

</div>

---

## 📦 Deployment

<div align="center">

```mermaid
flowchart LR
    classDef edge fill:#26A5E4,stroke:#81D4FA,color:#fff,stroke-width:2px
    classDef orch fill:#0B3D91,stroke:#00C9A7,color:#fff,stroke-width:2px
    classDef store fill:#F5A623,stroke:#FFD180,color:#1A1A2E,stroke-width:2px
    classDef llm fill:#6C5CE7,stroke:#A29BFE,color:#fff,stroke-width:2px

    TG(["📱 Telegram Cloud"])
    DB[("☁️ Supabase<br/>Postgres + pgvector")]
    OAI{{"✨ OpenAI"}}
    CRONX(["🌍 Optional external cron"])

    subgraph HOST["🐳 Docker Compose · one image, two services"]
        direction TB
        API["🚀 api<br/>uvicorn app:app :8000<br/>FastAPI + Telegram bot"]
        SCH["⏰ scheduler<br/>python3 scheduler.py<br/>APScheduler cron"]
        subgraph MCPS["🔌 MCP subprocesses · stdio"]
            YF["💹 Yahoo Finance"]
            WS["🌐 WebSense"]
        end
    end

    TG -- "webhook POST" --> API
    API -- "send_message" --> TG
    SCH -- "daily alerts" --> TG
    CRONX -. "POST /run-scheduler" .-> API
    API --> DB
    SCH --> DB
    API --> OAI
    SCH --> OAI
    API --> MCPS
    SCH --> MCPS

    class TG,CRONX edge
    class API,SCH orch
    class DB,YF,WS store
    class OAI llm
```

</div>

- 🌐 **Webhook mode:** on startup the API initialises the bot and, if `TELEGRAM_WEBHOOK_URL` is set, registers it with Telegram.
- ❤️ **Health checks:** `GET`/`HEAD /health` is ready for uptime monitors and PaaS probes.
- 🔁 **No scheduler container?** Point any external cron at `POST /run-scheduler`.

---

## 🧱 Project Structure

<div align="center">

```mermaid
flowchart LR
    classDef entry fill:#26A5E4,stroke:#81D4FA,color:#fff,stroke-width:2px
    classDef core fill:#0B3D91,stroke:#00C9A7,color:#fff,stroke-width:2px
    classDef agent fill:#6C5CE7,stroke:#A29BFE,color:#fff,stroke-width:2px
    classDef tool fill:#F5A623,stroke:#FFD180,color:#1A1A2E,stroke-width:2px
    classDef db fill:#00897B,stroke:#4DB6AC,color:#fff,stroke-width:2px

    APP["🚪 app.py"]
    SCHED["⏰ scheduler.py"]
    BOT["🤖 telegram_bot/bot.py"]
    PROC["📮 notification_engine/<br/>processor.py"]
    MAINWF["🕸️ fintel/main_workflow.py"]
    MONI["📡 monitoring/monitor.py"]
    RWF["🔬 research_agent/<br/>workflow.py + agents.py"]
    VWF["🔎 verification_agent/<br/>workflow.py + agents.py"]
    NSCH["🔔 notification_engine/<br/>scheduler.py"]
    QNA["💬 qna_agent/<br/>QNA · context_retriever · memory_manager"]
    IMG["📸 image_handler/<br/>retrieve_stocks.py"]
    WSRCH["🌐 web_search/<br/>search_tool · research_cleaner"]
    FMCP["💹 research_agent/<br/>finance_mcp.py"]
    YMCP["🔌 yahoo-finance-mcp/"]
    WMCP["🔌 WebSense-MCP/"]
    DBQ["🗄️ database/queries.py"]

    APP --> BOT
    APP --> PROC
    APP --> QNA
    APP --> IMG
    APP --> SCHED
    SCHED --> PROC
    PROC --> MAINWF
    MAINWF --> MONI
    MAINWF --> RWF
    MAINWF --> VWF
    MAINWF --> NSCH
    QNA --> RWF
    QNA --> VWF
    MONI --> FMCP
    RWF --> FMCP
    RWF --> WSRCH
    VWF --> WSRCH
    IMG --> WSRCH
    FMCP --> YMCP
    WSRCH --> WMCP
    MONI --> DBQ
    BOT --> DBQ
    QNA --> DBQ
    PROC --> DBQ

    class APP,SCHED,BOT entry
    class PROC,MAINWF,MONI,NSCH core
    class RWF,VWF,QNA,IMG agent
    class WSRCH,FMCP,YMCP,WMCP tool
    class DBQ db
```

</div>

```text
Fintel/
├── 🚪 app.py                          # FastAPI app, lifespan (bot startup + webhook), all endpoints
├── ⏰ scheduler.py                    # APScheduler: daily 12:00 IST → run_fintel()
├── 🐳 Dockerfile · compose.yml        # python:3.13-slim · api + scheduler services
├── 🕸️ langgraph.json                  # exposes research_agent & verification_agent to LangGraph Studio
├── 📋 requirements.txt
│
├── 🗄️ database/
│   └── queries.py                     # Supabase access layer + schema reference
│
├── 📱 telegram_bot/
│   └── bot.py                         # command handlers, photo handler, background /ask tasks
│
└── 🧠 fintel/
    ├── main_workflow.py               # master LangGraph: monitor → research → verify → notify
    │
    ├── 📡 monitoring/
    │   └── monitor.py                 # state diff, 5% rule, triggers, Materiality Filter Agent
    │
    ├── 🔬 research_agent/
    │   ├── workflow.py                # parallel fan-out / fan-in graph
    │   ├── agents.py                  # collectors + evidence-bound synthesiser
    │   ├── finance_mcp.py             # fastmcp client for Yahoo Finance
    │   └── yahoo-finance-mcp/         # bundled MCP server (MIT, upstream: Alex2Yang97)
    │
    ├── 🔎 verification_agent/
    │   ├── workflow.py                # dual-stream verification + critic loop
    │   └── agents.py                  # verifier, evidence extractor, targeted research, critic
    │
    ├── 🔔 notification_engine/
    │   ├── processor.py               # per-user orchestration + Telegram delivery
    │   └── scheduler.py               # summariser, qualifier, formatter, batcher
    │
    ├── 💬 qna_agent/
    │   ├── QNA.py                     # routing + grounded answers
    │   ├── context_retriever.py       # holdings · triggers · states · memories
    │   └── memory_manager.py          # mem0 + pgvector
    │
    ├── 📸 image_handler/
    │   └── retrieve_stocks.py         # vision extraction + ticker resolution
    │
    └── 🌐 web_search/
        ├── search_tool.py             # fastmcp client for WebSense
        ├── research_cleaner.py        # evidence cleaner + ticker extractor
        └── WebSense-MCP/              # bundled MCP server (MIT)
```

---

## 🚧 Limitations and Roadmap

Documented honestly, straight from how the code works today.

<div align="center">

| 🔍 Current behaviour | 💡 Why | 🛣️ Direction |
|:---|:---|:---|
| **Filing monitoring is scaffolded, not live** | `last_filing_id` is tracked end-to-end but not yet populated; announcements currently arrive through company-announcement web search during research | Plug in a real filings feed so a new filing escalates directly |
| **News detection compares the newest article URL only** | Cheap and deterministic — but the Materiality Filter intentionally won't escalate on a bare URL change | Pass article metadata to the filter for smarter news-only escalation |
| **`verified_events` table is defined but not written to by the pipeline** | Helpers (`save_verified_event`, `get_verified_events`) exist | Persist every verified finding for an auditable history |
| **Alerts format prices in ₹** | Built India-first (`.NS` suffix handling, IST schedule) | Per-ticker currency formatting |
| **Users are scanned sequentially** | Simple and predictable on rate limits | Bounded-concurrency scanning |
| **Web research uses keyless DuckDuckGo scraping** | Zero-cost and zero-setup | Optional premium search backend |

</div>

### 🗺️ Roadmap

- [ ] 📑 Live SEC / NSE / BSE filing ingestion
- [ ] 🧾 Persisted audit trail of verified events
- [ ] 💱 Multi-currency alert formatting
- [ ] ⚡ Concurrent per-user scanning
- [ ] 🕰️ Per-user schedules and quiet hours
- [ ] 📊 Weekly portfolio digest
- [ ] 🧪 Evaluation harness for verification accuracy

---

## 📜 Disclaimer

> ⚠️ **Fintel is an information tool, not financial advice.** It summarises and fact-checks publicly available information and is explicitly designed *not* to recommend buying, selling, or holding any security. AI systems can be wrong — always do your own research and consult a qualified professional before making investment decisions.

The bundled MCP servers (`yahoo-finance-mcp`, `WebSense-MCP`) retain their own licenses — see the `LICENSE` file in each folder.

---

<div align="center">

### 🌟 Engineering Highlights

✅ Multi-graph **LangGraph** architecture with parallel `Send` fan-out and conditional routing<br/>
✅ **Dual-stream verification** with a bounded critic loop — hallucinations caught per claim<br/>
✅ **Deterministic-first design** — code decides thresholds, diffs, triggers and final message format<br/>
✅ **MCP-native tooling** — market data and web search as swappable stdio servers<br/>
✅ **Per-user long-term memory** with mem0 + pgvector<br/>
✅ **Vision-powered onboarding** — a screenshot becomes a watchlist<br/>
✅ **Production plumbing** — webhooks, health checks, Docker Compose, background tasks, Telegram-safe batching

<br/>

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:1A1A2E,50:0B3D91,100:00C9A7&height=120&section=footer" width="100%"/>

<p>
  <b>Built with ☕ and a healthy distrust of unverified claims</b>
  &nbsp;·&nbsp;
  <a href="https://github.com/YOUR_USERNAME/Fintel">⭐ Star this repo</a>
</p>

</div>