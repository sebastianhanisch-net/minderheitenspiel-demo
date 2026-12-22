"""Presets: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen, Permalink einrasten."""

import mnh_constants as C
import mnh_evaluation as ev
import mnh_presets as P


def test_every_preset_has_help_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_values_are_inside_the_slider_bounds():
    for preset in C.PRESETS.values():
        assert C.M_MIN <= preset["m"] <= C.M_MAX and C.S_MIN <= preset["s"] <= C.S_MAX and 0 <= preset["seed"] <= C.SEED_MAX
        assert C.N_MIN <= preset["n"] <= C.N_MAX and (preset["n"] - C.N_MIN) % C.N_STEP == 0 and preset["n"] % 2 == 1
        assert isinstance(preset["zufall"], bool)


def test_n_ist_immer_ungerade_auf_dem_regler():
    ns = range(C.N_MIN, C.N_MAX + 1, C.N_STEP)
    assert all(n % 2 == 1 for n in ns) and ns[-1] == C.N_MAX


def test_default_preset_equals_the_default_settings():
    assert ev.Settings(**C.PRESETS[C.PRESET_STANDARD]) == ev.Settings()


def test_setting_specs_cover_every_preset_key():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_wahrheitswerte_aus_der_adresszeile():
    assert P._wahrheitswert("True") and P._wahrheitswert("1") and not P._wahrheitswert("False") and not P._wahrheitswert("0")
