from database.queries import *
from fintel.qna_agent.memory_manager import search_memory

def retrieve_context(user_id,question):

    stocks=get_user_stocks(user_id)
    triggers = get_active_trigger_for_user(user_id)

    ticker_states = []
    for stock in stocks:
        ticker = stock["ticker"]
        state = get_ticker_state(ticker)
        if state:
            ticker_states.append(state)

    memories = search_memory(user_id, question)

    return {
        "stocks":stocks,
        "triggers":triggers,
        "ticker_states":ticker_states,
        "memories":memories
    }


