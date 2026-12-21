"""Spec section 9.4, printed percentiles and both score columns; X4-14 may reuse."""
from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class ExampleRow:
    name: str
    percentiles: tuple[Decimal, ...]
    pdf_score: Decimal
    published_corrected: Decimal
    exact_corrected: Decimal


ROWS = (
    ExampleRow("DSP Large Cap Fund", (Decimal("79.2"), Decimal("83.3"), Decimal("95.7"), Decimal("50.0"), Decimal("93.8"), Decimal("100.0"), Decimal("58.3")), Decimal("74.5"), Decimal("84.2"), Decimal("84.245")),
    ExampleRow("Nippon India Large Cap Fund", (Decimal("91.7"), Decimal("95.8"), Decimal("73.9"), Decimal("65.2"), Decimal("37.5"), Decimal("100.0"), Decimal("87.5")), Decimal("70.8"), Decimal("77.7"), Decimal("77.705")),
    ExampleRow("Bandhan Large Cap Fund", (Decimal("87.5"), Decimal("87.5"), Decimal("78.3"), Decimal("82.6"), Decimal("22.9"), Decimal("100.0"), Decimal("41.7")), Decimal("67.8"), Decimal("74.0"), Decimal("73.980")),
    ExampleRow("Invesco India Large Cap Fund", (Decimal("95.8"), Decimal("91.7"), Decimal("56.5"), Decimal("56.5"), Decimal("52.1"), Decimal("100.0"), Decimal("45.8")), Decimal("65.2"), Decimal("72.8"), Decimal("72.795")),
    ExampleRow("Taurus Large Cap Fund", (Decimal("100.0"), Decimal("100.0"), Decimal("50.0"), Decimal("100.0"), Decimal("8.3"), Decimal("100.0"), Decimal("0.0")), Decimal("63.3"), Decimal("68.8"), Decimal("68.745")),
    ExampleRow("Edelweiss Large Cap Fund", (Decimal("58.3"), Decimal("41.7"), Decimal("91.3"), Decimal("69.6"), Decimal("62.5"), Decimal("100.0"), Decimal("29.2")), Decimal("60.4"), Decimal("68.5"), Decimal("68.535")),
    ExampleRow("Canara Robeco Large Cap Fund", (Decimal("70.8"), Decimal("45.8"), Decimal("69.6"), Decimal("78.3"), Decimal("52.1"), Decimal("100.0"), Decimal("70.8")), Decimal("60.0"), Decimal("67.6"), Decimal("67.615")),
    ExampleRow("HSBC Large Cap Fund", (Decimal("54.2"), Decimal("58.3"), Decimal("65.2"), Decimal("47.8"), Decimal("93.8"), Decimal("100.0"), Decimal("33.3")), Decimal("56.7"), Decimal("66.4"), Decimal("66.400")),
    ExampleRow("AXIS Large Cap Fund", (Decimal("25.0"), Decimal("29.2"), Decimal("87.0"), Decimal("95.7"), Decimal("43.8"), Decimal("100.0"), Decimal("75.0")), Decimal("53.8"), Decimal("61.0"), Decimal("61.020")),
    ExampleRow("ICICI Pru Large Cap Fund", (Decimal("75.0"), Decimal("75.0"), Decimal("30.4"), Decimal("4.3"), Decimal("70.8"), Decimal("100.0"), Decimal("100.0")), Decimal("51.4"), Decimal("59.9"), Decimal("59.900")),
    ExampleRow("PGIM India Large Cap Fund", (Decimal("8.3"), Decimal("8.3"), Decimal("100.0"), Decimal("91.3"), Decimal("79.2"), Decimal("100.0"), Decimal("12.5")), Decimal("50.6"), Decimal("59.5"), Decimal("59.540")),
    ExampleRow("Franklin India Large Cap Fund", (Decimal("50.0"), Decimal("54.2"), Decimal("52.2"), Decimal("73.9"), Decimal("43.8"), Decimal("100.0"), Decimal("50.0")), Decimal("50.4"), Decimal("57.6"), Decimal("57.640")),
    ExampleRow("Baroda BNP Paribas Large Cap Fund", (Decimal("83.3"), Decimal("79.2"), Decimal("13.0"), Decimal("26.1"), Decimal("75.0"), Decimal("100.0"), Decimal("54.2")), Decimal("49.6"), Decimal("58.4"), Decimal("58.360")),
    ExampleRow("HDFC Large Cap Fund", (Decimal("62.5"), Decimal("70.8"), Decimal("17.4"), Decimal("8.7"), Decimal("83.3"), Decimal("100.0"), Decimal("91.7")), Decimal("46.3"), Decimal("55.4"), Decimal("55.420")),
    ExampleRow("SBI Large Cap Fund", (Decimal("41.7"), Decimal("50.0"), Decimal("43.5"), Decimal("34.8"), Decimal("29.2"), Decimal("100.0"), Decimal("95.8")), Decimal("42.9"), Decimal("49.3"), Decimal("49.365")),
    ExampleRow("Aditya Birla SL Large Cap Fund", (Decimal("37.5"), Decimal("33.3"), Decimal("34.8"), Decimal("13.0"), Decimal("100.0"), Decimal("100.0"), Decimal("83.3")), Decimal("41.7"), Decimal("51.7"), Decimal("51.660")),
    ExampleRow("Mirae Asset Large Cap Fund", (Decimal("20.8"), Decimal("12.5"), Decimal("60.9"), Decimal("39.1"), Decimal("66.7"), Decimal("100.0"), Decimal("79.2")), Decimal("40.8"), Decimal("49.1"), Decimal("49.135")),
    ExampleRow("Tata Large Cap Fund", (Decimal("66.7"), Decimal("62.5"), Decimal("8.7"), Decimal("30.4"), Decimal("58.3"), Decimal("100.0"), Decimal("37.5")), Decimal("40.6"), Decimal("48.6"), Decimal("48.550")),
    ExampleRow("UTI-Large Cap Fund", (Decimal("4.2"), Decimal("0.0"), Decimal("82.6"), Decimal("87.0"), Decimal("0.0"), Decimal("100.0"), Decimal("62.5")), Decimal("38.3"), Decimal("43.3"), Decimal("43.315")),
    ExampleRow("Union Largecap Fund", (Decimal("16.7"), Decimal("20.8"), Decimal("47.8"), Decimal("60.9"), Decimal("16.7"), Decimal("100.0"), Decimal("20.8")), Decimal("32.2"), Decimal("38.0"), Decimal("38.045")),
    ExampleRow("Groww Large Cap Fund", (Decimal("33.3"), Decimal("37.5"), Decimal("26.1"), Decimal("43.5"), Decimal("22.9"), Decimal("100.0"), Decimal("4.2")), Decimal("30.7"), Decimal("36.8"), Decimal("36.805")),
    ExampleRow("Kotak Large Cap Fund", (Decimal("29.2"), Decimal("25.0"), Decimal("4.3"), Decimal("0.0"), Decimal("87.5"), Decimal("100.0"), Decimal("66.7")), Decimal("27.8"), Decimal("37.1"), Decimal("37.125")),
    ExampleRow("JM Large Cap Fund", (Decimal("45.8"), Decimal("66.7"), Decimal("0.0"), Decimal("21.7"), Decimal("4.2"), Decimal("100.0"), Decimal("8.3")), Decimal("27.2"), Decimal("32.4"), Decimal("32.380")),
    ExampleRow("LIC MF Large Cap Fund", (Decimal("0.0"), Decimal("16.7"), Decimal("39.1"), Decimal("52.2"), Decimal("12.5"), Decimal("100.0"), Decimal("25.0")), Decimal("25.0"), Decimal("30.6"), Decimal("30.625")),
    ExampleRow("Mahindra Manulife Large Cap Fund", (Decimal("12.5"), Decimal("4.2"), Decimal("21.7"), Decimal("17.4"), Decimal("33.3"), Decimal("100.0"), Decimal("16.7")), Decimal("19.5"), Decimal("26.1"), Decimal("26.125")),
)
