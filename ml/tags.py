"""Keep the `tags` column as plain Python lists."""

import numpy as np
import pandas as pd


def with_list_tags(df: pd.DataFrame) -> pd.DataFrame:
    """
    Parquet engines disagree on list columns: pyarrow returns NumPy arrays,
    fastparquet returns lists. The rest of the code expects lists, so convert
    right after reading.
    """
    if "tags" in df.columns:
        df["tags"] = df["tags"].apply(lambda t: t.tolist() if isinstance(t, np.ndarray) else t)
    return df
