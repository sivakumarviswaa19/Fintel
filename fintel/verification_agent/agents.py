from dotenv import load_dotenv
load_dotenv()
import os

import json
import asyncio
from tavily import TavilyClient
from fintel.web_search.search_tool import web_search
from fintel.web_search.research_cleaner import clean_web_search

from langchain_openai import ChatOpenAI
llm=ChatOpenAI(model="gpt-5.6-luna",api_key=os.getenv("OPENAI_API_KEY"))

client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY2"))


def extract_verification_tasks(research_output):

    claims=research_output.get("claims_to_verify",[])
    verification_tasks=[]

    for claim in claims:
        if isinstance(claim, str):

            verification_tasks.append({
                "claim": claim,
                "event_id": None
            })
        elif isinstance(claim, dict):

            verification_tasks.append({
                "claim": claim.get("claim", ""),
                "event_id": claim.get("event_id")
            })


    return verification_tasks

def assess_findings_agent(research_output):

    findings=research_output["findings"]
    verified_output=[]

    for finding in findings:

        verification=verify_claim(finding["claim"],finding["evidence"])

        verified_output.append({
            "claim": finding["claim"],
            "event_id":finding.get("event_id"),
            "evidence": finding["evidence"],
            "source": finding["source"],
            "type":finding["type"],
            "url": finding["url"],
            "verification": verification,
            "source_status":finding["status"]
        })

    return verified_output

async def targeted_research(ticker,claims_to_verify):

    research_output=[]
    claims_to_verify=claims_to_verify[:2]

    for claim in claims_to_verify:
        query = f"{ticker} {claim['claim']}"
        web_output=await web_search(query)

        if web_output is None:
            research_output.append({
                "claim": claim["claim"],
                "results": [],
                "event_id": claim.get("event_id"),
                "search_status": "failed"
            })
            continue
        try:
            response=await asyncio.to_thread(
                clean_web_search,
                web_output,
                query
            )

            research_output.append({
                "claim": claim["claim"],
                "results":response["evidence"][:3],
                "event_id":claim.get("event_id"),
                "search_status":"completed"
            })
        except Exception as e:
            print(f"[VERIFICATION] Cleaning failed: {e}")

            research_output.append({
                "claim": claim["claim"],
                "results": [],
                "event_id": claim.get("event_id"),
                "search_status": "failed"
            })

    return research_output

def extract_relevant_evidence(ticker,research_output):
    findings=[]

    for claim in research_output:
        prompt = f"""
                You are an Evidence Extraction Agent in a financial intelligence system.
                Your task is to extract only the relevant factual evidence from
                web search results that can help investigate the given claim.
                CLAIM:
                {claim["claim"]}
                WEB SEARCH RESULTS:
                {claim["results"]}
                TICKER:
                {ticker}
                
                IMPORTANT RULES:
                1. Use ONLY the information contained in the supplied search results.
                2. Ignore results that are unrelated to the claim.
                3. Do not verify the claim yourself.
                4. Do not assume information that is not explicitly stated.
                5. Preserve exact numbers, dates, names, and other important facts.
                6. Prefer evidence from primary or authoritative sources when available.
                7. If multiple sources report the same fact, include the strongest
                   and most relevant sources.
                8. Do not turn speculation or opinion into factual evidence.
                9. If the search results contain no useful evidence, return an empty
                   evidence list.
                10. Return ONLY valid JSON.
                Return exactly this structure:
                {{
                    "claim": "...",
                    "evidence": [
                        {{
                            "fact": "...",
                            "source": "...",
                            "url": "...",
                            "source_type": "official | filing | news | other"
                        }}
                    ],
                    "data_gaps": [
                        "..."
                    ]
                }}
                
                If the search results contain no useful evidence, return an empty evidence list.
                Only use evidence that is directly relevant to the ticker/company
                specified above. Ignore results about other companies, even if they
                match the general topic of the claim.
                """
        response=llm.invoke(prompt).content
        response=response.replace("```json","").replace("```","").strip()
        response=json.loads(response)

        verification=verify_claim(response["claim"],response["evidence"])
        findings.append({
            "event_id":claim.get("event_id"),
            "claim": claim["claim"],
            "evidence": response["evidence"],
            "data_gaps": response["data_gaps"],
            "verification": verification
        })

    return findings

def verify_claim(claim, evidence):

    prompt = f"""
    You are a Verification Agent in a financial intelligence system.

    Your task is to verify ONE claim using ONLY the supplied evidence.

    CLAIM:
    {claim}

    EVIDENCE:
    {evidence}

    IMPORTANT RULES:

    1. Use ONLY the supplied evidence. Do not use outside knowledge.
    2. Do not assume information that is not explicitly present in the evidence.
    3. Carefully check numerical values, dates, names, percentages, and other
       factual details.
    4. If the evidence directly supports the claim, mark it "supported".
    5. If the evidence directly contradicts the claim, mark it "contradicted".
    6. If the evidence is insufficient to establish the claim, mark it "insufficient".
    7. Do not infer causation unless the evidence explicitly establishes causation.
    8. A source existing does not automatically mean the claim is verified.
    9. Your confidence refers to confidence in the verification_agent decision.
    10. If multiple pieces of evidence conflict, mention the conflict in the reason.
    11. Return ONLY valid JSON. Do not include markdown or additional text.

    Return exactly this JSON structure:

    {{
        "claim": "...",
        "status": "supported | contradicted | insufficient",
        "confidence": "high | medium | low",
        "reason": "Brief explanation of why the supplied evidence does or does not support the claim."
    }}
    """

    response = llm.invoke(prompt).content

    response = response.replace("```json", "").replace("```", "").strip()

    return json.loads(response)

def verification_critic_agent(verification_results):
    verification_critic_prompt = f"""
        You are the Final Verification Critic in a financial intelligence system.

        Your task is to review the verification_agent results and decide whether they
        are sufficiently reliable to finalize the research.

        The default assumption should be that the verification is DONE unless there
        is a clear, specific reason it is not. Do not look for reasons to continue
        research — look for a genuine blocker that would make the final output
        materially misleading if left unresolved.

        The goal is NOT perfect verification of every detail, and it is NOT to
        chase every "insufficient" tag. Minor gaps, partial sourcing, or claims of
        secondary importance should be accepted as-is.

        VERIFICATION RESULTS:
        {verification_results}

        IMPORTANT RULES:

        1. Default to satisfactory = true unless a specific, important claim is
           both materially significant AND meaningfully unsupported.
        2. Only the most important 1-2 claims (if any) should ever drive a
           decision to continue research — never minor or tangential ones.
        3. A claim marked "insufficient" is NOT on its own a reason to continue.
           Only escalate it if it is central to the overall finding.
        4. Partial or incomplete evidence on a secondary claim is acceptable —
           do not require completeness, only reasonableness.
        5. If evidence conflicts, only treat it as a blocker if the conflict is
           on a claim central enough that leaving it unresolved would make the
           final output misleading. Minor or peripheral conflicts are acceptable
           to leave noted but unresolved.
        6. Never request further research purely to gather additional sources,
           additional confidence, or more thoroughness when existing evidence is
           already reasonable.
        7. When genuinely uncertain whether to continue, prefer stopping.
        8. Do not perform new research yourself.
        9. Return ONLY valid JSON.

        Return exactly this structure:

        {{
            "satisfactory": true | false,
            "reason": "Brief explanation of why the current verification is or is not sufficient.",
            "claims_needing_research": [
                "Only include claims that are both materially important and genuinely unresolved. Leave this empty in most cases."
            ]
        }}
        """

    response=llm.invoke(verification_critic_prompt).content
    response = response.replace("```json", "").replace("```", "").strip()
    return json.loads(response)



