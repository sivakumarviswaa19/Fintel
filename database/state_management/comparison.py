from datetime import datetime

def compare_price_state(previous_state:dict,current_state:dict) -> dict:
    previous_price = (
        previous_state.get("last_price")
        if previous_state is not None
        else None
    )
    price_difference=None
    percent=None
    changed=False
    new_quote=False
    if previous_price is None:
        pass

    else:
        last_time=previous_state.get("price_timestamp")
        this_time=current_state.get("price_timestamp")
        if last_time is not None and this_time is not None:
            previous_time = datetime.fromisoformat(last_time)
            current_time = datetime.fromisoformat(this_time)

            if previous_time<current_time:
                new_quote=True

        previous_price=float(previous_price)
        current_price=float(current_state.get("last_price"))
        price_difference=current_price-previous_price
        percent=(price_difference/previous_price)*100
        if (price_difference!=0):
            changed=True


    return {
        "ticker":current_state["ticker"],
        "previous_price": previous_price,
        "current_price": current_state.get("last_price"),
        "price_difference": price_difference,
        "percentage_difference":percent,
        "changed":changed,
        "new_quote": new_quote
    }

