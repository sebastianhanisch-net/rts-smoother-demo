"""End-to-end Smoke-Test via Streamlits offiziellem AppTest-Framework: laedt app.py mit den
Standardeinstellungen, klickt jeden Preset-Button und faehrt jeden Slider an seine Grenzen und prueft, dass
kein Python-Fehler auftritt - insbesondere `streamlit.errors.StreamlitDuplicateElementId` (mehrere
st.plotly_chart-Aufrufe ohne eindeutiges key= koennen zufaellig identischen Inhalt rendern und kollidieren)
und `StreamlitAPIException` bei Slidern mit berechneten Grenzen (min == max)."""

import os

from streamlit.testing.v1 import AppTest

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = 180
AUTOPLAY_MARKER = "\u25b6"  # Auto-Play-Buttons (Animation mit sleep) im Smoke-Test auslassen


def _fresh_app() -> AppTest:
    at = AppTest.from_file(APP_PATH)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def test_app_loads_without_exception():
    _fresh_app()


def test_every_button_click_does_not_raise():
    labels = [b.label for b in _fresh_app().button]
    assert labels, "keine Buttons gefunden"
    for index, label in enumerate(labels):
        if AUTOPLAY_MARKER in label:
            continue
        at = _fresh_app()
        at.button[index].click().run(timeout=TIMEOUT)
        assert not at.exception, (label, [str(e) for e in at.exception])


def test_every_slider_at_its_min_and_max_does_not_raise():
    labels = [s.label for s in _fresh_app().slider]
    assert labels, "keine Slider gefunden"
    for index, label in enumerate(labels):
        for edge in ("min", "max"):
            at = _fresh_app()
            slider = at.slider[index]
            value = slider.min if edge == "min" else slider.max
            if isinstance(slider.value, int):
                value = int(value)
            slider.set_value(value).run(timeout=TIMEOUT)
            assert not at.exception, (label, edge, [str(e) for e in at.exception])


def test_the_radio_does_not_raise():
    for option in ("an", "aus"):
        at = _fresh_app()
        at.radio[0].set_value(option).run(timeout=TIMEOUT)
        assert not at.exception, (option, [str(e) for e in at.exception])


def test_extreme_combination_does_not_raise():
    at = _fresh_app()
    for s in at.slider:
        s.set_value(s.max)
    at.radio[0].set_value("aus")
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]


def test_experiment_buttons_compute_and_show_their_verdict():
    for key, marker in (("run_sigma", "verringert der Glätter"), ("run_lag", "Anteil des Gewinns"), ("run_tunnel", "ohne GPS und ohne Radsensor")):
        at = _fresh_app()
        at.button(key=key).click().run(timeout=TIMEOUT)
        assert not at.exception, (key, [str(e) for e in at.exception])
        assert any(marker in i.value for i in at.info), key


def _info_text(at):
    return " ".join(i.value for i in at.info)


def test_small_gain_verdict_does_not_name_a_switched_off_wheel_sensor():
    at = _fresh_app()
    at.radio[0].set_value("aus")
    at.number_input[0].set_value(8)
    at.run(timeout=TIMEOUT)
    text = _info_text(at)
    assert "Glätter ist nur" in text
    assert "Radsensor" not in text and "wenig Rauschen" not in text


def test_sigma_experiment_makes_no_general_claim_about_the_percentage():
    at = _fresh_app()
    at.radio[0].set_value("aus").run(timeout=TIMEOUT)
    at.button(key="run_sigma").click().run(timeout=TIMEOUT)
    text = _info_text(at)
    assert "73 %" in text and "61 %" in text          # ohne Radsensor fällt der Anteil mit dem Rauschen
    assert "Je verrauschter" not in text


def test_lag_shares_above_one_are_marked_instead_of_printed():
    at = _fresh_app()
    for slider, value in zip(("sigma_slider", "q_slider", "tunnel_slider"), (30.0, 0.8, 40)):
        at.slider(key=slider).set_value(value)
    at.run(timeout=TIMEOUT)
    at.button(key="run_lag").click().run(timeout=TIMEOUT)
    text = _info_text(at)
    assert "40 s Verzögerung: über 100 %" in text
    assert "141 %" not in text and "115 %" not in text
