"""Build full-text email search requests for OpenSearch."""


def build_search_query(recipient, keyword, folder="INBOX", limit=25):
    if not recipient or "@" not in recipient:
        raise ValueError("Invalid recipient")

    if not keyword or not keyword.strip():
        raise ValueError("Search keyword required")

    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 100:
        raise ValueError("Limit must be between 1 and 100")

    if folder not in ("INBOX", "LATE", "ALL"):
        raise ValueError("Unsupported search folder")

    filters = [
        {"term": {"recipient": recipient.strip().lower()}}
    ]

    if folder != "ALL":
        filters.append({"term": {"folder": folder}})

    return {
        "size": limit,
        "query": {
            "bool": {
                "filter": filters,
                "must": [
                    {
                        "multi_match": {
                            "query": keyword.strip(),
                            "fields": ["subject^3", "body"]
                        }
                    }
                ]
            }
        },
        "_source": [
            "recipient", "message_id", "sender",
            "subject", "folder", "event_time"
        ]
    }
