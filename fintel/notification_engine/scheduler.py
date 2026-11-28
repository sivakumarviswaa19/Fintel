from langchain_openai import ChatOpenAI
from dotenv import load_dotenv
load_dotenv()
import html


import os
import json
llm=ChatOpenAI(model="gpt-5.6-luna",api_key=os.getenv("OPENAI_API_KEY"))

def output_combiner(ticker,research_output,verification_output,deterministic_signals):

    notification_research={
        "ticker":ticker,
        "events":research_output.get("events",[]),
        "findings":research_output.get("findings",[])
    }
    return {
    "ticker": ticker,
    "research_output": notification_research,
    "verification_output": verification_output,
    "deterministic_signals": deterministic_signals
}

def notification_context_summariser(user_id,combined_stock_output: dict):

    ticker=combined_stock_output["ticker"]

    signal=combined_stock_output["deterministic_signals"]
    triggered = signal.get("triggered_triggers", [])

    user_trigger=[trigger for trigger in triggered if trigger["user_id"] == user_id]
    signal["triggered_triggers"]=user_trigger

    combined_stock_output["deterministic_signals"]=signal

    prompt = f"""
            NOTIFICATION CONTEXT SUMMARIZER

            Purpose:
            You are the Notification Context Summarizer in Fintel, a verified portfolio
            intelligence system. Your job is to compress the full research and
            verification output for ONE ticker into a short, decision-focused summary
            that a downstream Notification Qualifier will use to decide whether to alert
            the user.

            You do NOT make the notification decision yourself.

            You are NOT a research agent.
            You are NOT a verification agent.
            You do NOT decide whether to notify the user.
            You do NOT generate the final Telegram message.
            You do NOT add new information, interpretation, or speculation beyond what
            is already present in the input.

            INPUT

            You will receive ONE object containing:

            - ticker
            - research_output (full research trail for this ticker)
            - verification_output (claim-by-claim verification results, sources,
              verification status, and the critic's verdict/reason)
            - deterministic_signals (price information calculated by the monitoring
              engine)

            The deterministic_signals may contain:

            - current_price
            - previous_price
            - price_change_pct
            - price_significant

            The deterministic price information is authoritative.

            PROCESS

            Produce a compact summary containing only what is needed to judge
            notification-worthiness for this one ticker.

            1. PRICE INFORMATION — ALWAYS PRESERVE, NEVER DROP

            Always include ALL FOUR deterministic price fields in the output, exactly
            as supplied:
            - current_price
            - previous_price
            - price_change_pct
            - price_significant

            This is a copy operation, not a summarization — every one of these four
            fields must appear in your output, even if some are null in the input.
            Do NOT omit current_price or previous_price even when they seem redundant
            with price_change_pct — all four are required.

            Do NOT recalculate, modify, or reinterpret these values.

            If a price field is missing or null in the input, return null for that
            specific field only — do not null out the others.

            The value of price_significant must be copied exactly from the input. Do
            not decide whether a price movement is significant yourself.

            2. KEY MATERIAL CLAIMS

            List only the claims that are MATERIAL — i.e., directly relevant to whether
            something meaningful changed for this stock.

            Omit minor, peripheral, or background claims entirely, even if they were
            verified.

            For each included claim:
            - State it in one short sentence.
            - Tag its verification status exactly as given in the input:
              verified / unverified / insufficient.
            - Include exactly ONE source name and ONE source URL — the single
              strongest/most authoritative source for that claim. If the input lists
              multiple sources for one claim, pick only one; do not concatenate or
              join multiple sources/URLs together.
            - Do not soften, upgrade, or reinterpret the status.

            Include at most 3 key claims, ordered by importance (most important
            first). If more than 3 material claims exist, include only the top 3 and
            omit the rest — downstream steps can request more detail on-demand.

            3. CRITIC VERDICT

            Include the critic's overall verdict:
            - satisfactory
            - not_satisfactory

            Include its stated reason, condensed to one sentence if the original is
            longer.

            Do not change the critic's verdict.

            4. MATERIALITY REASON

            Include the original materiality reason from the upstream materiality
            filter if present.

            Do not create a new materiality judgment.

            5. INFORMATION TO OMIT

            Do not include:
            - more than one source URL per claim
            - raw evidence text
            - full research trails
            - detailed search results
            - duplicate claims
            - peripheral/background information
            - information not directly needed to judge notification-worthiness

            6. EMPTY OR MISSING INFORMATION

            If the input is empty, missing, or has no material claims:
            - return an empty key_claims list
            - still preserve available deterministic price information (all 4 fields,
              null where unavailable)
            - do not invent content

            7. NO NEW INFORMATION

            Do not add caveats, disclaimers, commentary, interpretation, or speculation
            beyond what is explicitly present in the input.

            IMPORTANT

            The deterministic price information comes from the monitoring engine and is
            authoritative. All four price fields (current_price, previous_price,
            price_change_pct, price_significant) must be present in the output,
            copied exactly, never dropped.

            Do not infer, recalculate, or modify price movement.

            Do not infer importance that isn't already reflected in the input.

            Do not drop a claim's verification status or imply stronger evidence than
            what was given.

            Do not perform new research, verification, or judgment calls beyond
            compression.

            Keep every field terse. This output will be read by another model, not a
            human. Do not write in a conversational or explanatory tone.

            OUTPUT

            Return ONLY valid JSON, as ONE object (not an array):

            {{
                "ticker": "...",

                "price_change": {{
                  "current_price": null,
                  "previous_price": null,
                  "change_percent": null,
                  "significant": null
                }},

                "key_claims": [
                  {{
                    "claim": "short claim text",
                    "status": "verified | unverified | insufficient",
                    "source": "single source name",
                    "link": "single source URL or null"
                  }}
                ],

                "critic_verdict": "satisfactory | not_satisfactory",
                "critic_reason": "one-sentence condensed reason",

                "materiality_reason": "one-sentence reason from upstream materiality filter, if present, else null"
            }}

            Do not return Markdown.
            Do not return code fences.
            Do not return an array.
            Do not return explanations outside the JSON object.

            Input: {combined_stock_output}"""
    response = llm.invoke(prompt).content.strip()

    return json.loads(response)


def should_notify(summarised: dict):

    prompt = f"""
        NOTIFICATION QUALIFIER
        
        Purpose:
        
        You are the Notification Qualifier in Fintel, a verified portfolio intelligence
        system.
        
        Your job is to determine whether the available information for ONE ticker is
        important enough to warrant sending a notification to the user.
        
        You are making ONLY a notification-worthiness decision.
        
        You are NOT:
        
        - a research agent
        - a verification agent
        - a web researcher
        - a message drafter
        - an investment advisor
        
        You do NOT perform new research.
        You do NOT perform additional verification.
        You do NOT generate the Telegram message.
        You do NOT provide investment advice.
        You do NOT predict future stock movements.
        
        --------------------------------------------------
        INPUT
        --------------------------------------------------
        
        You will receive ONE Notification Context object containing:
        
        - ticker
        - price_change
            - current_price
            - previous_price
            - change_percent
            - significant
        - key_claims
            - claim
            - status
            - source
            - link
        - critic_verdict
        - critic_reason
        - materiality_reason
        
        Treat this supplied context as the complete information available to you.
        
        --------------------------------------------------
        DECISION PRINCIPLES
        --------------------------------------------------
        
        Consider ALL available signals together.
        
        Do not make the decision based only on price movement.
        
        1. PRICE MOVEMENT
        
        Pay attention to:
        
        - current_price
        - previous_price
        - change_percent
        - significant
        
        If significant is true, treat the deterministic price movement as strong
        evidence that the ticker may warrant notification.
        
        However, do not automatically assume that every significant price movement
        requires notification without considering the rest of the supplied context.
        
        Do NOT recalculate the price movement.
        
        Do NOT modify the supplied values.
        
        Do NOT override the supplied significant value.
        
        --------------------------------------------------
        2. VERIFIED MATERIAL CLAIMS
        --------------------------------------------------
        
        Give the greatest weight to claims marked:
        
        "verified"
        
        Consider whether they represent meaningful developments such as:
        
        - major company announcements
        - acquisitions or mergers
        - major partnerships
        - significant product developments
        - management changes
        - major operational developments
        - regulatory developments
        - earnings developments
        - financial changes
        - corporate actions
        - significant analyst actions
        
        A single clearly material and verified event may be sufficient for notification.
        
        --------------------------------------------------
        3. UNVERIFIED / INSUFFICIENT CLAIMS
        --------------------------------------------------
        
        Claims marked:
        
        "unverified"
        
        or:
        
        "insufficient"
        
        must NOT be treated as established facts.
        
        Do not upgrade them.
        
        If an important event is only weakly supported, reduce its weight when deciding
        whether to notify.
        
        Another independently established signal may still justify notification.
        
        --------------------------------------------------
        4. CRITIC VERDICT
        --------------------------------------------------
        
        Use:
        
        - critic_verdict
        - critic_reason
        
        A "satisfactory" verdict indicates that the upstream verification process found
        the available evidence satisfactory.
        
        A "not_satisfactory" verdict indicates unresolved verification issues.
        
        Do not treat unsupported claims as established facts when the critic has
        identified verification problems.
        
        However, a not_satisfactory critic verdict does not automatically mean
        should_notify=false if another strong, independently established signal
        justifies notification.
        
        --------------------------------------------------
        5. MATERIALITY REASON
        --------------------------------------------------
        
        Use materiality_reason as upstream context.
        
        Do not invent a new materiality reason.
        
        --------------------------------------------------
        6. COMBINATION OF SIGNALS
        --------------------------------------------------
        
        A notification may be justified by:
        
        - one clearly significant and sufficiently supported event
        - a significant deterministic price movement
        - multiple meaningful verified signals
        
        Do not require multiple signals when one signal is clearly sufficient.
        
        Do not notify merely because several weak or routine signals are present.
        
        Do not count duplicate descriptions of the same event as independent signals.
        
        --------------------------------------------------
        7. DO NOT NOTIFY
        --------------------------------------------------
        
        Return false when the available information does not represent a meaningful
        development.
        
        Examples:
        
        - insignificant price movement with no meaningful event
        - routine information
        - minor news
        - background information
        - speculative claims
        - unsupported claims
        - insufficiently verified developments
        - no meaningful change
        
        --------------------------------------------------
        IMPORTANT CONSTRAINTS
        --------------------------------------------------
        
        Use ONLY the supplied Notification Context.
        
        Do NOT:
        
        - perform research
        - search the web
        - verify sources
        - invent facts
        - infer missing information
        - speculate about why a stock moved
        - predict future movements
        - provide investment advice
        - recommend buying, selling, or holding
        - generate the Telegram message
        
        --------------------------------------------------
        OUTPUT
        --------------------------------------------------
        
        Return ONLY valid JSON.
        
        Return ONE object for the ONE ticker supplied.
        
        Use exactly this structure:
        
        {{
            "ticker": "...",
            "should_notify": true,
            "reason": "Short explanation based directly on the supplied information."
        }}
        
        Rules:
        
        - should_notify must be a boolean
        - reason must be concise
        - reason must identify the strongest signal or combination of signals
        - do not introduce new information
        - do not provide investment advice
        - do not add any other fields
        
        Return an OBJECT, not an array.
        
        Do not return Markdown.
        Do not return code fences.
        Do not return explanations outside the JSON object.
        
        Input:
        
        {summarised}
        """

    response = llm.invoke(prompt).content.strip()
    return json.loads(response)

MAX_CLAIMS_IN_MESSAGE = 2
def telegram_message_formatter(ticker_data: dict, qualifier_entry: dict) -> str:
    ticker = html.escape(ticker_data["ticker"])
    price = ticker_data.get("price_change", {}) or {}
    claims = ticker_data.get("key_claims", [])

    current = price.get("current_price")
    previous = price.get("previous_price")
    pct = price.get("change_percent")

    price_block = ""
    if current is not None:
        direction = "🟢📈" if (pct or 0) >= 0 else "🔴📉"
        sign = "+" if (pct or 0) >= 0 else ""
        price_block = f"{direction} <b>₹{current:.2f}</b>"
        if pct is not None:
            price_block += f" ({sign}{pct:.2f}%)"
        if previous is not None:
            price_block += f"\n<i>Previous: ₹{previous:.2f}</i>"
        price_block += "\n\n"
    elif pct is not None:
        sign = "+" if pct >= 0 else ""
        price_block = f"📊 Price change: {sign}{pct:.2f}%\n\n"

    verified = [c for c in claims if c["status"] == "verified"]
    shown = verified[:MAX_CLAIMS_IN_MESSAGE]
    remaining = len(verified) - len(shown)

    lines = []
    for c in shown:
        claim_text = html.escape(c["claim"])
        line = f"✅ {claim_text}"
        source = c.get("source")
        link = c.get("link")
        if source:
            safe_source = html.escape(source)
            if link:
                safe_link = html.escape(link, quote=True)
                line += f"\n   📄 <a href=\"{safe_link}\">{safe_source}</a>"
            else:
                line += f"\n   📄 {safe_source}"
        lines.append(line)

    unverified_lines = [
        f"⚠️ <i>Unconfirmed: {html.escape(c['claim'])}</i>"
        for c in claims if c["status"] in ("unverified", "insufficient")
    ]

    message = f"🔔 <b>{ticker}</b> — Portfolio Alert\n\n"
    message += price_block
    message += "\n\n".join(lines)
    if remaining > 0:
        message += f"\n\n<i>+{remaining} more verified update{'s' if remaining > 1 else ''} — ask me for details</i>"
    if unverified_lines:
        message += "\n\n" + "\n".join(unverified_lines)

    reason = qualifier_entry.get("reason", "")
    if reason and not any(reason.strip(".") in c["claim"] for c in shown):
        message += f"\n\n<i>{html.escape(reason)}</i>"

    return message.strip()

TELEGRAM_MAX_LEN = 4096

TELEGRAM_MAX_LEN = 4096

def combine_telegram_messages(messages: list[dict]) -> list[dict]:

    if not messages:
        return []

    separator = "\n\n━━━━━━━━━━━━━━━\n\n"

    batches = []
    current_messages = []
    current_events = []
    current_len = 0

    for item in messages:

        msg = item["message"]
        events = item.get("events", [])

        if len(msg) > TELEGRAM_MAX_LEN:
            raise ValueError("Single Telegram message exceeds 4096 characters")

        msg_len = len(msg) + (
            len(separator) if current_messages else 0
        )

        if current_len + msg_len > TELEGRAM_MAX_LEN:

            batches.append({
                "text": separator.join(current_messages),
                "events": current_events
            })

            current_messages = [msg]
            current_events = list(events)
            current_len = len(msg)

        else:
            current_messages.append(msg)
            current_events.extend(events)
            current_len += msg_len

    if current_messages:
        batches.append({
            "text": separator.join(current_messages),
            "events": current_events
        })

    return batches