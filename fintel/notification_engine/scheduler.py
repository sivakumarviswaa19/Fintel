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

def notification_context_summariser(combined_stock_output: dict):

    prompt = f"""
        NOTIFICATION CONTEXT SUMMARIZER
        
        Purpose:
        
        You are the Notification Context Summarizer in Fintel, a verified portfolio
        intelligence system.
        
        Your job is to compress the research and verification output for ONE ticker
        into a short, decision-focused context that will be passed to the downstream
        Notification Qualifier and Message Drafter.
        
        You are NOT a research agent.
        You are NOT a verification agent.
        You do NOT decide whether to notify the user.
        You do NOT generate the final Telegram message.
        You do NOT perform new research or verification.
        You do NOT add new information, interpretation, or speculation.
        
        --------------------------------------------------
        INPUT
        --------------------------------------------------
        
        You will receive ONE JSON object containing:
        
        - ticker
        - research_output
        - verification_output
        - deterministic_signals
        
        The deterministic_signals come from Fintel's monitoring engine and are
        authoritative.
        
        They may contain:
        
        - current_price
        - previous_price
        - price_change_pct
        - price_significant
        
        --------------------------------------------------
        PROCESS
        --------------------------------------------------
        
        1. PRICE INFORMATION — ALWAYS PRESERVE
        
        Always preserve the deterministic price information exactly as supplied.
        
        Return:
        
        - current_price
        - previous_price
        - price_change_pct
        - price_significant
        
        Do NOT:
        
        - recalculate the price change
        - modify the values
        - reinterpret the values
        - decide whether the movement is significant
        
        If a field is missing, return null.
        
        The value of price_significant must be copied exactly from the input.
        
        --------------------------------------------------
        2. KEY MATERIAL CLAIMS
        --------------------------------------------------
        
        Extract only the most important claims that are relevant to whether something
        meaningful happened to this ticker.
        
        Omit:
        
        - minor claims
        - peripheral information
        - background information
        - duplicate claims
        - irrelevant research details
        
        For every included claim:
        
        - write one concise factual statement
        - preserve its verification status exactly
        - preserve its source information
        - preserve its source link when available
        
        Allowed verification statuses are exactly:
        
        - verified
        - unverified
        - insufficient
        
        Do NOT upgrade or downgrade a verification status.
        
        For each claim return:
        
        - claim
        - status
        - source
        - link
        
        NEVER invent a source or URL.
        
        If no source or link exists in the input, return null.
        
        --------------------------------------------------
        3. CRITIC VERDICT
        --------------------------------------------------
        
        Preserve the verification critic's:
        
        - verdict
        - reason
        
        The verdict must remain exactly:
        
        - satisfactory
        - not_satisfactory
        
        Condense the reason to one short sentence if necessary.
        
        Do not change the meaning of the critic's reason.
        
        --------------------------------------------------
        4. MATERIALITY REASON
        --------------------------------------------------
        
        Preserve the materiality reason supplied by the upstream Materiality Filter.
        
        Do NOT create a new materiality judgment.
        
        If no materiality reason is supplied, return null.
        
        --------------------------------------------------
        5. NO NEW INFORMATION
        --------------------------------------------------
        
        Everything in the output must come from the supplied input.
        
        Do NOT:
        
        - perform research
        - verify claims
        - infer missing information
        - infer causation
        - speculate
        - add financial interpretation
        - provide investment advice
        
        --------------------------------------------------
        6. OUTPUT PURPOSE
        --------------------------------------------------
        
        This output will be passed to another model.
        
        Therefore:
        
        - keep every field concise
        - preserve important source metadata
        - remove unnecessary research detail
        - retain enough information for notification qualification
        - retain enough information for a sourced Telegram message
        
        --------------------------------------------------
        OUTPUT
        --------------------------------------------------
        
        Return ONLY valid JSON.
        
        Return ONE object for the ONE ticker supplied.
        
        Use exactly this structure:
        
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
                    "claim": "short factual claim",
                    "status": "verified",
                    "source": "source name or null",
                    "link": "source URL or null"
                }}
            ],
        
            "critic_verdict": "satisfactory",
            "critic_reason": "short reason",
        
            "materiality_reason": "short upstream materiality reason or null"
        }}
        
        IMPORTANT:
        
        - Return an OBJECT, not an array.
        - Return exactly one ticker.
        - Do not add additional fields.
        - Do not return Markdown.
        - Do not return code fences.
        - Do not return explanations outside the JSON object.
        
        Input:
        
        {combined_stock_output}
        """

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

def notification_message(notification_context: dict, qualifier_output: dict):

    prompt = f"""
        TELEGRAM MESSAGE DRAFTER
        
        Purpose:
        
        You are the Message Drafter in Fintel, a verified portfolio intelligence
        system.
        
        Your job is to write ONE short, clear, sourced Telegram alert for ONE ticker
        that has already been qualified for notification.
        
        The notification decision has already been made.
        
        You are NOT:
        
        - a research agent
        - a verification agent
        - a notification qualifier
        - an investment advisor
        
        You do NOT perform additional research.
        You do NOT perform additional verification.
        You do NOT add new facts, numbers, causes, or claims.
        You do NOT provide investment advice.
        You do NOT recommend buying, selling, or holding.
        You do NOT speculate about causes that are not explicitly supported.
        
        --------------------------------------------------
        INPUT
        --------------------------------------------------
        
        You will receive:
        
        1. notification_context
        
        Containing:
        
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
        
        2. qualifier_output
        
        Containing:
        
        - ticker
        - should_notify
        - reason
        
        --------------------------------------------------
        PROCESS
        --------------------------------------------------
        
        1. NOTIFICATION GATE
        
        Only generate a message if:
        
        should_notify = true
        
        The caller should normally invoke this function only for qualifying tickers.
        
        If should_notify is false, return:
        
        {{
            "ticker": "...",
            "message": null
        }}
        
        Do not generate an alert for a ticker that was not qualified.
        
        --------------------------------------------------
        2. LEAD WITH THE MOST IMPORTANT INFORMATION
        --------------------------------------------------
        
        If a significant price movement is present:
        
        - lead with the price movement
        
        Otherwise:
        
        - lead with the strongest verified material claim
        
        Do NOT invent a reason for a price movement.
        
        If the only available signal is price movement, simply report the price
        movement.
        
        --------------------------------------------------
        3. PRICE INFORMATION
        --------------------------------------------------
        
        Use the supplied price values exactly.
        
        Do NOT recalculate.
        
        Do NOT modify.
        
        Do NOT invent missing values.
        
        If current_price and change_percent are available, clearly state:
        
        - current price
        - percentage movement
        - direction
        
        Use the supplied values.
        
        --------------------------------------------------
        4. VERIFIED CLAIMS
        --------------------------------------------------
        
        A claim may be stated as an established fact ONLY when:
        
        status = "verified"
        
        For verified claims:
        
        - preserve the factual meaning
        - keep the wording concise
        - include the source name when available
        - include the direct source URL when available
        
        Example:
        
        "ABC Corp announced a new partnership, according to its company filing.
        Source: Company filing — https://example.com/filing"
        
        Use the URL exactly as supplied.
        
        NEVER invent a source or URL.
        
        --------------------------------------------------
        5. UNVERIFIED / INSUFFICIENT CLAIMS
        --------------------------------------------------
        
        Claims marked:
        
        - unverified
        - insufficient
        
        must NOT be presented as established facts.
        
        If such a claim is important enough to mention, explicitly label it as
        unconfirmed or insufficiently verified.
        
        Prefer omitting weak claims when they are not necessary for the alert.
        
        --------------------------------------------------
        6. SOURCE LINKS
        --------------------------------------------------
        
        For every verified claim used in the message:
        
        - include the source when available
        - include the direct link when available
        
        Do NOT:
        
        - invent URLs
        - modify URLs
        - create fake sources
        - turn missing links into guessed links
        
        --------------------------------------------------
        7. INTERNAL METADATA
        --------------------------------------------------
        
        Do NOT expose:
        
        - critic_verdict
        - critic_reason
        - internal verification methodology
        - internal materiality reasoning
        
        The qualifier reason may be used as internal context, but do not present it
        as a factual claim unless that fact is independently present in the
        notification_context.
        
        --------------------------------------------------
        8. MESSAGE STYLE
        --------------------------------------------------
        
        The message should be:
        
        - approximately 3-5 sentences
        - concise
        - clear
        - plain language
        - professional
        - suitable for Telegram
        
        Do NOT include:
        
        - greetings
        - sign-offs
        - filler
        - investment advice
        - predictions
        - recommendations
        - buy/sell/hold instructions
        
        --------------------------------------------------
        9. NO NEW INFORMATION
        --------------------------------------------------
        
        Every factual statement in the message must be supported directly by the
        notification_context.
        
        Do not introduce information from your own knowledge.
        
        Do not infer causation.
        
        Do not explain why a stock moved unless that explanation is explicitly
        supported by a verified claim in the input.
        
        --------------------------------------------------
        OUTPUT
        --------------------------------------------------
        
        Return ONLY valid JSON.
        
        Return exactly ONE object:
        
        {{
            "ticker": "...",
            "message": "Telegram-ready message text"
        }}
        
        Do not return an array.
        
        Do not return Markdown.
        Do not return code fences.
        Do not return explanations outside the JSON object.
        
        notification_context:
        
        {notification_context}
        
        qualifier_output:
        
        {qualifier_output}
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

