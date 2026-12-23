"""Keep the `tags` column as plain Python lists."""

import sys

import numpy as np
import pandas as pd


def with_list_tags(df: pd.DataFrame) -> pd.DataFrame:
    """
    Parquet engines disagree on list columns: pyarrow returns NumPy arrays,
    fastparquet returns lists. The rest of the code expects lists, so convert
    right after reading.
    """
    if "tags" in df.columns:
        # The same few hundred tag names repeat across every game, so keep one copy of each
        df["tags"] = df["tags"].apply(
            lambda t: [sys.intern(str(tag)) for tag in t] if isinstance(t, (list, np.ndarray)) else t
        )
    return df
