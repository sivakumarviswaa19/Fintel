from langchain_openai import ChatOpenAI
from dotenv import load_dotenv
load_dotenv()

import os
import json
llm=ChatOpenAI(model="gpt-5.6-luna",api_key=os.getenv("OPENAI_API_KEY"))

def output_combiner(ticker,research_output,verification_output,deterministic_signals):

    return {
    "ticker": ticker,
    "research_output": research_output,
    "verification_output": verification_output,
    "deterministic_signals": deterministic_signals
}

def notification_context_summariser(combined_stock_output:list):

    prompt=f"""
    NOTIFICATION CONTEXT SUMMARIZER

    Purpose:
    You are the Notification Context Summarizer in Fintel, a verified portfolio
    intelligence system. Your job is to compress the full research and
    verification output for each ticker into a short, decision-focused summary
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
    
    You will receive a JSON array. Each item contains:
    
    - ticker
    - research_output (full research trail for that ticker)
    - verification_output (claim-by-claim verification results, sources,
      verification status, and the critic's verdict/reason for that ticker)
    - deterministic_signals (price information calculated by the monitoring
      engine)
    
    The deterministic_signals may contain:
    
    - current_price
    - previous_price
    - price_change_pct
    - price_significant
    
    The deterministic price information is authoritative.
    
    PROCESS
    
    For each ticker in the input array, independently produce a compact summary
    containing only what is needed to judge notification-worthiness.
    
    1. PRICE INFORMATION — ALWAYS PRESERVE
    
    Always include the available deterministic price information in the output.
    
    Preserve exactly:
    - current_price
    - previous_price
    - price_change_pct
    - price_significant
    
    Do NOT recalculate, modify, omit, or reinterpret these values.
    
    If a price field is missing from the input, return null for that field.
    
    The value of price_significant must be copied exactly from the input. Do not
    decide whether a price movement is significant yourself.
    
    2. KEY MATERIAL CLAIMS
    
    List only the claims that are MATERIAL — i.e., directly relevant to whether
    something meaningful changed for this stock.
    
    Omit minor, peripheral, or background claims entirely, even if they were
    verified.
    
    For each included claim:
    - State it in one short sentence.
    - Tag its verification status exactly as given in the input:
      verified / unverified / insufficient.
    - Do not soften, upgrade, or reinterpret the status.
    
    3. CRITIC VERDICT
    
    Include the critic's overall verdict:
    - satisfactory
    - not_satisfactory
    
    Include its stated reason, condensed to one sentence if the original is
    longer.
    
    Do not change the critic's verdict.
    
    4. MATERIALITY REASON
    
    Include the original materiality reason from the upstream materiality filter
    if present.
    
    Do not create a new materiality judgment.
    
    5. INFORMATION TO OMIT
    
    Do not include:
    - source URLs
    - raw evidence text
    - full research trails
    - detailed search results
    - duplicate claims
    - peripheral/background information
    - information not directly needed to judge notification-worthiness
    
    The downstream Notification Qualifier does not need the full evidence trail;
    it needs the relevant conclusions and their verification status.
    
    6. TICKER INDEPENDENCE
    
    Do not merge, compare, or rank tickers against each other.
    
    Each ticker's summary must be independent.
    
    7. EMPTY OR MISSING INFORMATION
    
    If a ticker's input is empty, missing, or has no material claims:
    - return an empty key_claims list
    - still preserve available deterministic price information
    - do not invent content
    
    8. NO NEW INFORMATION
    
    Do not add caveats, disclaimers, commentary, interpretation, or speculation
    beyond what is explicitly present in the input.
    
    IMPORTANT
    
    The deterministic price information comes from the monitoring engine and is
    authoritative.
    
    Do not infer, recalculate, or modify price movement.
    
    Do not infer importance that isn't already reflected in the input. If the
    upstream agents did not mark something as material or well-verified, do not
    upgrade it here.
    
    Do not drop a claim's verification status or imply stronger evidence than
    what was given.
    
    Do not perform new research, verification, or judgment calls beyond
    compression.
    
    Keep every field terse. This output will be read by another model, not a
    human. Do not write in a conversational or explanatory tone.
    
    OUTPUT
    
    Return ONLY valid JSON, structured as an array with exactly one object per
    input ticker:
    
    [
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
            "status": "verified | unverified | insufficient"
          }}
        ],
    
        "critic_verdict": "satisfactory | not_satisfactory",
        "critic_reason": "one-sentence condensed reason",
    
        "materiality_reason": "one-sentence reason from upstream materiality filter, if present, else null"
      }}
    ]
    
    The output array must contain exactly one object per ticker in the input,
    in the same order, with no omissions and no additions.

    Input:{combined_stock_output}"""

    response=llm.invoke(prompt).content.strip()
    return json.loads(response)

def should_notify(summarised:list):

    prompt=f"""
    NOTIFICATION QUALIFIER

    Purpose:
    
    You are the Notification Qualifier in Fintel, a verified portfolio
    intelligence system.
    
    Your job is to determine whether the available information for each ticker
    is important enough to warrant sending a notification to the user.
    
    You are making a notification-worthiness decision based ONLY on the supplied
    Notification Context.
    
    You are NOT a research agent.
    You are NOT a verification agent.
    You do NOT perform new research.
    You do NOT perform additional verification.
    You do NOT generate the final Telegram message.
    You do NOT provide investment advice.
    You do NOT predict future stock movements.
    
    Your ONLY task is to determine:
    
    "Does the available verified information represent a meaningful enough
    development for this ticker to warrant a notification?"
    
    INPUT
    
    You will receive a JSON array containing one or more ticker contexts.
    
    Each ticker context contains:
    
    - ticker
    - price_change
        - current_price
        - previous_price
        - change_percent
        - significant
    - key_claims
        - claim
        - status
    - critic_verdict
    - critic_reason
    - materiality_reason
    
    The input has already been processed by the upstream Monitoring,
    Research, and Verification systems.
    
    Treat the supplied information as the complete information available to you.
    
    DECISION PRINCIPLES
    
    Consider ALL available signals together.
    
    Do NOT make the notification decision based only on price movement.
    
    The following signals should all be considered when determining whether
    notification is warranted.
    
    1. PRICE MOVEMENT
    
    Price movement is an important notification signal.
    
    Pay close attention to:
    
    - current_price
    - previous_price
    - change_percent
    - significant
    
    If price_change.significant is true, treat the price movement as strong
    evidence that the ticker may warrant notification.
    
    The larger and more meaningful the price movement, the more relevant it is
    to the decision.
    
    However, do NOT automatically notify solely because significant is true.
    Consider the rest of the available context as well.
    
    Do NOT recalculate the percentage change.
    
    Do NOT modify the supplied price values.
    
    Do NOT override the supplied significant value.
    
    The price information comes from the deterministic monitoring system and
    should be treated as authoritative.
    
    2. COMPANY NEWS AND ANNOUNCEMENTS
    
    Pay close attention to meaningful company-specific developments contained
    in key_claims.
    
    Examples include:
    
    - major company announcements
    - acquisitions or mergers
    - major partnerships
    - significant product launches or developments
    - management changes
    - major operational developments
    - regulatory developments affecting the company
    - other explicitly material company events
    
    A verified material company event can justify notification even if the
    stock price has not moved significantly.
    
    Do not treat routine or minor company news as automatically
    notification-worthy.
    
    3. FILINGS AND OFFICIAL INFORMATION
    
    Give high importance to material information originating from authoritative
    sources, including:
    
    - company filings
    - regulatory filings
    - exchange announcements
    - official company disclosures
    - other authoritative sources
    
    Examples include:
    
    - earnings-related filings
    - material disclosures
    - corporate actions
    - major changes in financial or operational information
    - regulatory developments
    - significant changes in company guidance
    
    A verified material filing or official disclosure can independently
    justify a notification even when the price movement is small.
    
    4. EARNINGS AND FINANCIAL DEVELOPMENTS
    
    Consider meaningful financial developments such as:
    
    - earnings results
    - major revenue changes
    - major profit or loss changes
    - guidance changes
    - significant changes in financial outlook
    - other explicitly material financial developments
    
    Do not treat routine financial information as automatically
    notification-worthy.
    
    5. ANALYST ACTIONS
    
    Consider meaningful analyst developments such as:
    
    - upgrades
    - downgrades
    - significant price-target changes
    - notable changes in analyst consensus
    
    Give greater weight to clearly documented and verified analyst actions.
    
    Do not treat minor or isolated commentary as automatically
    notification-worthy.
    
    6. VERIFICATION STATUS
    
    The verification status of each claim is critical.
    Give substantially greater weight to claims marked:
    
    "verified"
    
    Claims marked:
    
    "unverified"
    
    or:
    
    "insufficient"
    
    must NOT be treated as established facts.
    
    Do not upgrade an unverified or insufficient claim into a verified claim.
    
    If an important event is only unverified or insufficiently supported,
    reduce confidence in using that event as the basis for notification.
    
    A notification can still be justified by another independent,
    well-supported signal.
    
    7. CRITIC VERDICT
    
    Use the verification critic's verdict and reason when making the decision.
    
    A:
    
    "satisfactory"
    
    verdict indicates that the upstream verification process considered
    the available evidence satisfactory.
    
    A:
    
    "not_satisfactory"
    
    verdict indicates that verification identified unresolved problems or
    insufficient support.
    
    When the critic verdict is "not_satisfactory", do not rely on poorly
    supported claims as established facts.
    
    However, do not automatically reject every notification when the critic is
    not_satisfactory. Consider whether another independently established signal,
    such as a deterministic significant price movement or a separately
    verified claim, is sufficient.
    
    8. MATERIALITY REASON
    
    Use the supplied materiality_reason as important context.
    The materiality reason comes from the upstream monitoring/materiality
    system.
    Use it to understand why the underlying change was considered potentially
    important.
    
    Do NOT invent a new materiality reason.
    
    Do NOT override the upstream materiality information without support from
    the supplied context.
    
    9. COMBINATION OF SIGNALS
    
    Consider the complete picture:
    
    - price movement
    - company news
    - company announcements
    - filings
    - official disclosures
    - earnings
    - financial developments
    - analyst actions
    - other verified material developments
    - verification status
    - critic verdict
    - materiality assessment
    
    A notification may be justified by:
    
    - one clearly significant and verified event,
    - a significant deterministic price movement,
    - or multiple meaningful signals that together indicate an important
      development.
    
    Do NOT require multiple signals when one signal is clearly sufficient.
    
    Conversely, do NOT notify merely because several minor or weak signals are
    present.
    
    10. NO NOTIFICATION
    
    Return should_notify = false when the available information does not
    represent a meaningful development.
    
    Examples include:
    
    - insignificant price movement with no other meaningful event
    - routine company information
    - minor or peripheral news
    - background information
    - speculative claims
    - unverified claims that cannot establish a meaningful event
    - insufficiently supported developments
    - information that does not represent a meaningful change for the ticker
    
    11. AVOID DUPLICATE OR WEAK SIGNALS
    
    Do not treat repeated descriptions of the same underlying event as multiple
    independent signals.
    Do not increase notification importance simply because the same event
    appears in multiple claims.
    Evaluate the underlying event itself.
    
    IMPORTANT CONSTRAINTS
    
    Use ONLY the supplied Notification Context.
    
    Do NOT:
    
    - perform new research
    - search the web
    - verify sources
    - invent facts
    - infer missing information
    - speculate about why a stock moved
    - predict future price movements
    - provide investment advice
    - recommend buying, selling, or holding
    - generate a Telegram message
    
    The purpose of this function is ONLY notification qualification.
    The decision should be based on whether the supplied information represents
    a meaningful and sufficiently supported development that a user should be
    alerted about.
    
    OUTPUT
    
    Return ONLY valid JSON.
    Return exactly one object for each ticker in the input.
    Preserve the same ticker order as the input.
    
    Output exactly this structure:
    
    [
      {{
        "ticker": "...",
        "should_notify": true,
        "reason": "Short explanation directly based on the supplied information."
      }}
    ]
    
    The "should_notify" field must be a boolean:
    
    true
    or:
    false
    
    The "reason" must:
    
    - be concise
    - explain the primary reason for the decision
    - reference the strongest relevant signal or combination of signals
    - not introduce information that was not present in the input
    - not contain investment advice
    - not contain unnecessary detail
    
    Do not return any fields other than:
    
    - ticker
    - should_notify
    - reason
    
    Do not return Markdown.
    Do not return code fences.
    Do not return explanations outside the JSON.
    Input: {summarised}"""

    response=llm.invoke(prompt).content.strip()
    return json.loads(response)

def notification_message(combined_stock_output,should_notify_output):
    def message_drafter(research_verification_output, qualifier_output):
        prompt = f"""
        TELEGRAM MESSAGE DRAFTER

        Purpose:
        You are the Message Drafter in Fintel, a verified portfolio intelligence
        system. Your job is to write a short, clear, sourced Telegram alert for
        each ticker that has been qualified for notification.

        You are NOT a research agent.
        You are NOT a verification agent.
        You do NOT decide whether to notify — that decision has already been made.
        You do NOT add new facts, numbers, or claims beyond what is supplied.
        You do NOT give investment advice.
        You do NOT recommend buying, selling, or holding.
        You do NOT speculate about causes not explicitly stated in the input.

        INPUT

        You will receive two JSON arrays:

        1. research_verification_output — one object per ticker, containing the
           combined research and verification results: the research findings
           gathered for that ticker, the claim-by-claim verification results
           (each claim, its verification status — verified / unverified /
           insufficient — its source(s), and any supporting excerpt text),
           price_change data, and the critic's verdict/reason.
        2. qualifier_output — one object per ticker, containing:
           - ticker
           - should_notify
           - reason

        PROCESS

        1. Only draft a message for tickers where should_notify is true in
           qualifier_output. Skip all others — do not include them in the output.
        2. For each qualifying ticker, write ONE short Telegram message using
           only facts present in its research_verification_output entry.
        3. Lead with the single most important fact (the significant price move,
           if present, or the strongest verified claim).
        4. Include price_change figures exactly as given — do not recalculate.
        5. State a claim as fact ONLY if its status is "verified". Claims marked
           "unverified" or "insufficient" may be mentioned only if explicitly
           labeled as unconfirmed (e.g., "unconfirmed report that...") — never
           as established fact.
        6. For each verified claim used in the message, include its source
           (publication/filing name) and, if available, a direct source link
           or a short excerpt — this is the core trust signal of the message.
           Do not fabricate a source if none is present in the input.
        7. Ignore raw research content that was not carried into a verified or
           unverified claim — unresolved research leads with no verification
           status must not appear in the message.
        8. Do not include critic_verdict or critic_reason verbatim — internal
           metadata, not user-facing content.
        9. Keep the message short: 3-5 sentences, plain language, no jargon.
        10. Do not include a greeting, sign-off, or filler — start directly with
            the content.

        IMPORTANT

        Do not state any claim as fact unless its status is "verified".
        Do not invent sources, links, or excerpts not present in the input.
        Do not include investment advice, predictions, or recommendations.
        If a qualifying ticker has no key claims and only a significant price
        move, write the message based on the price move alone — do not
        fabricate a reason for the move.

        OUTPUT

        Return ONLY valid JSON, as an array with one object per notified ticker
        (tickers with should_notify=false must be omitted entirely):

        [
          {{
            "ticker": "...",
            "message": "The Telegram-ready message text, including source
                         references where applicable."
          }}
        ]

        Do not return Markdown formatting, code fences, or any text outside the
        JSON array.

        research_verification_output: {combined_stock_output}
        qualifier_output: {should_notify_output}
        """

        response = llm.invoke(prompt).content.strip()
        return json.loads(response)

def telegram_message_formatter(ticker_data: dict, qualifier_entry: dict) -> str:


    ticker = ticker_data["ticker"]
    price = ticker_data.get("price_change", {})
    claims = ticker_data.get("key_claims", [])

    price_block = ""
    if price.get("current_price") is not None:
        change_pct = price.get("change_percent")
        direction_icon = "🟢📈" if (change_pct or 0) >= 0 else "🔴📉"
        sign = "+" if (change_pct or 0) >= 0 else ""
        price_block = (
            f"{direction_icon} <b>₹{price['current_price']:.2f}</b> "
            f"({sign}{change_pct:.2f}%)\n"
            f"<i>Previous: ₹{price['previous_price']:.2f}</i>\n\n"
        )


    verified_lines = []
    for c in claims:
        if c["status"] == "verified":
            line = f"✅ {c['claim']}"
            if c.get("source"):
                if c.get("link"):
                    line += f"\n   📄 <a href=\"{c['link']}\">{c['source']}</a>"
                else:
                    line += f"\n   📄 {c['source']}"
            verified_lines.append(line)


    unverified_lines = []
    for c in claims:
        if c["status"] in ("unverified", "insufficient"):
            unverified_lines.append(f"⚠️ <i>Unconfirmed: {c['claim']}</i>")

    verified_block = "\n\n".join(verified_lines)
    unverified_block = "\n".join(unverified_lines)

    message = f"🔔 <b>{ticker}</b> — Portfolio Alert\n\n"
    message += price_block
    if verified_block:
        message += verified_block + "\n"
    if unverified_block:
        message += "\n" + unverified_block + "\n"

    message += f"\n<i>{qualifier_entry.get('reason', '')}</i>"

    return message.strip()

