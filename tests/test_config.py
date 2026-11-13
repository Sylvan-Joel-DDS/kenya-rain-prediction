from kenya_rain.config import load_config


def test_config_has_five_cities_and_valid_split():
    cfg = load_config()
    assert set(cfg["cities"]) == {"nairobi", "eldoret", "kisumu", "mombasa", "nakuru"}
    s = cfg["model"]["split"]
    assert s["train_years"][1] < s["validation_years"][0] <= s["validation_years"][1] < s["test_years"][0]


def test_all_six_hourly_variables_configured():
    assert len(load_config()["data"]["hourly_variables"]) == 6
