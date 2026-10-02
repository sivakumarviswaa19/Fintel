from dotenv import load_dotenv
load_dotenv()
import os

import json

from tavily import TavilyClient

from langchain_openai import ChatOpenAI
llm=ChatOpenAI(model="gpt-5.6-luna",api_key=os.getenv("OPENAI_API_KEY"))

client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY2"))


def extract_verification_tasks(research_output):

    claims=research_output["claims_to_verify"]
    verification_tasks=[]

    for claim in claims:
        verification_tasks.append({
            "claim":claim
        })

    return verification_tasks

def assess_findings_agent(research_output):

    findings=research_output["findings"]
    verified_output=[]

    for finding in findings:

        verification=verify_claim(finding["claim"],finding["evidence"])

        verified_output.append({
            "claim": finding["claim"],
            "evidence": finding["evidence"],
            "source": finding["source"],
            "url": finding["url"],
            "verification": verification
        })

    return verified_output

def targeted_research(claims_to_verify):

    research_output=[]
    for claim in claims_to_verify:

        response = client.search(
            query=claim["claim"],
            search_depth="advanced",
            max_results=5
        )

        research_output.append({
            "claim": claim["claim"],
            "results":response["results"]
        })

    return research_output

def extract_relevant_evidence(research_output):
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
                """
        response=llm.invoke(prompt).content
        response=response.replace("```json","").replace("```","").strip()
        response=json.loads(response)

        verification=verify_claim(response["claim"],response["evidence"])
        findings.append({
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

    The goal is NOT perfect verification_agent of every minor detail.
    The goal is to ensure that the important claims have reasonable evidence
    and that there are no major unresolved contradictions.

    VERIFICATION RESULTS:
    {verification_results}

    IMPORTANT RULES:

    1. Review the overall verification_agent results.
    2. Focus primarily on MATERIAL and IMPORTANT claims.
    3. Do not require additional research for every minor uncertainty.
    4. If most important claims are adequately supported, the verification_agent
       can be considered satisfactory.
    5. Claims marked "insufficient" do not automatically require another
       research cycle.
    6. Only request further research when an unresolved claim is important
       enough that leaving it unresolved could materially reduce the
       reliability of the final research.
    7. If evidence conflicts, determine whether the conflict is important
       enough to require further research.
    8. Do not require additional research simply to obtain more sources
       when the existing evidence is already reasonably sufficient.
    9. Prefer stopping rather than repeatedly researching low-impact details.
    10. Do not perform new research yourself.
    11. Return ONLY valid JSON.

    Return exactly this structure:

    {{
        "satisfactory": true | false,
        "reason": "Brief explanation of why the current verification_agent is or is not sufficient.",
        "claims_needing_research": [
            "Only include important claims where additional research would materially improve reliability."
        ]
    }}
    """

    response=llm.invoke(verification_critic_prompt).content
    response = response.replace("```json", "").replace("```", "").strip()
    return json.loads(response)



