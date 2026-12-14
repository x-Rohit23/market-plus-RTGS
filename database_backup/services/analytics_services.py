def calculate_ratios(rtgs_count, neft_count, rtgs_amount, neft_amount):

    total_count = rtgs_count + neft_count
    total_amount = rtgs_amount + neft_amount

    return {
        "rtgs_count_share": (
            rtgs_count / total_count * 100 if total_count else 0
        ),

        "neft_count_share": (
            neft_count / total_count * 100 if total_count else 0
        ),

        "rtgs_value_share": (
            rtgs_amount / total_amount * 100 if total_amount else 0
        ),

        "neft_value_share": (
            neft_amount / total_amount * 100 if total_amount else 0
        ),

        "count_ratio": (
            rtgs_count / neft_count if neft_count else None
        ),

        "value_ratio": (
            rtgs_amount / neft_amount if neft_amount else None
        )
    }