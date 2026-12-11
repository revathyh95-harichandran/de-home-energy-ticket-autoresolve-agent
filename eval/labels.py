"""Load the hidden labels. Only the evaluation reads them; the pipeline never does."""

import pandas as pd

from resolver.db import read_only_connection


def load_labels() -> pd.DataFrame:
    """Return one row per ticket: true intent, action, team, key facts and the lookup flag."""
    cursor = read_only_connection().cursor()
    result = cursor.execute("""SELECT ticket_id, intent AS true_intent, true_action, true_team, key_facts,
                                      needs_lookup, must_reach_person, ticket_language FROM labels""")
    names = [col[0] for col in result.description]
    return pd.DataFrame(result.fetchall(), columns=names)
