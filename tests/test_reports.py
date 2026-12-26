"""The new model against curves read from the scope pictures of the reports of 2024."""

import pytest

from drivelab import experiments as ex


@pytest.fixture(scope="module")
def found():
    return ex.against_reports()


def test_laboratory_5_is_the_same_motor(found):
    b = found["lab5"]["blocks"]
    assert b["rms_speed_la_0.028"] < 1.14  # one pixel of the old picture
    assert found["lab5"]["peak_speed_la_0.028"] == pytest.approx(b["peak_speed_report"], abs=1.2)


def test_the_second_model_had_a_tenth_of_the_inductance(found):
    t = found["lab5"]["transfer_functions"]
    assert t["rms_speed_la_0.0028"] < 1.14 < t["rms_speed_la_0.028"]
    assert found["lab5"]["peak_speed_la_0.0028"] == pytest.approx(t["peak_speed_report"], abs=1.2)


@pytest.mark.parametrize("name", ["two_transistors", "three_transistors"])
def test_laboratory_8(found, name):
    x = found["lab8"][name]
    assert x["rms_speed"] < 1.43
    assert x["peak_current"] == pytest.approx(x["peak_current_report"], abs=0.7)
    assert x["lowest_current"] == pytest.approx(x["lowest_current_report"], abs=0.7)
