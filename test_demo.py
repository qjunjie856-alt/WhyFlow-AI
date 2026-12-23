from streamlit.testing.v1 import AppTest

a = AppTest.from_file("app.py", default_timeout=20).run()
assert not a.exception and not a.file_uploader
a.radio[0].set_value("Investigate").run()
for q, expected in [
    ("Why did delivery delays increase this week?", "23.2%"),
    ("Only North", "120 / 272"),
    ("Adjust for weather", "30.6"),
    ("查看订单1007", "23.8"),
]:
    a.text_input[0].set_value(q).run()
    a.button[1].click().run()
    assert not a.exception and expected in str(
        a.session_state.active["result"]["lines"]
    )
print("PASS")
