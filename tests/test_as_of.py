import pandas as pd
import pytest

from ml.train import as_of_split


def sample():
    return pd.DataFrame({
        "purchase_ts": pd.to_datetime(["2018-02-28", "2018-02-28", "2018-03-01",
                                       "2018-04-01", "2018-04-30", "2018-05-01",
                                       "2018-06-01", "2018-09-01"]),
        "delivered_at": pd.to_datetime(["2018-03-31", "2018-04-01", "2018-03-15",
                                       "2018-05-31", "2018-06-01", "2018-05-02",
                                       "2018-09-01", "2018-09-02"]),
    })


def test_wait_windows_and_cutoffs():
    tr, va, te, audit = as_of_split(sample())
    assert [list(x.index) for x in (tr, va, te)] == [[0], [3], [6]]
    assert all("delivered_at" not in x for x in (tr, va, te))
    assert audit == {"train_excluded_pending": 1, "val_excluded_pending": 1,
                     "outside_windows": 3}


@pytest.mark.parametrize("value", [pd.NaT, pd.Timestamp("2018-01-01")])
def test_invalid_delivery(value):
    df = sample()
    df.loc[0, "delivered_at"] = value
    with pytest.raises(ValueError, match="delivery"):
        as_of_split(df)


def test_empty_validation():
    with pytest.raises(ValueError, match="Empty"):
        as_of_split(sample().drop(index=3))
