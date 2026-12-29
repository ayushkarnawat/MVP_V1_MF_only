"""Benchmark names as the November 2026 factsheets wrap them."""
import pytest

from app.services.analytics.benchmark_layouts import benchmark_block


@pytest.mark.parametrize("page, expected", [
    ("Benchmark Index :\nBSE India \nManufacturing Index \nTotal Return Index \n(TRI): 50% and BSE \n"
     "India Infrastructure \nIndex TRI: 50%\nAUM ` Crore",
     "BSE India Manufacturing Index Total Return Index (TRI): 50% and BSE India Infrastructure Index TRI: 50%"),
    ("Benchmark Index :\nNIFTY MidSmallcap \n400 Total Return Index \n(TRI): 70%; CRISIL \n"
     "Short Term Bond Index: \n30%\nAUM ` Crore",
     "NIFTY MidSmallcap 400 Total Return Index (TRI): 70%; CRISIL Short Term Bond Index: 30%"),
    ("Benchmark Index : Nifty 500 Total\nReturn Index\nAUM", "Nifty 500 Total Return Index"),
    ("Benchmark Name: Domestic Prices of Gold\nName of Fund Manager:\nMr. A B", "Domestic Prices of Gold"),
    ("Benchmark: Domestic Price of Gold Name of Fund Managers: For Equity Component\nMr. A B",
     "Domestic Price of Gold"),
    ("Benchmark Name : Nifty Private Bank Total\nReturn Index Low\nAUM", "Nifty Private Bank Total Return Index"),
    ("Benchmark: Nifty 500 TRI\nTotal Expense Ratio\n1.2%", "Nifty 500 TRI"),
])
def test_wrapped_names(page, expected):
    assert benchmark_block("bank", page, None)[0] == expected
