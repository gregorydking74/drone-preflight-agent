from agent import enforce_rules

print(enforce_rules("VERDICT: GO", [{"weather_ok": False}]))  # should flip to NO-GO
print("---")
print(enforce_rules("VERDICT: GO", []))                       # never checked, NO-GO
print("---")
print(enforce_rules("Looks fine!", [{"weather_ok": True}]))   # no verdict, NO-GO
print("---")
print(enforce_rules("VERDICT: GO", [{"weather_ok": True}]))   # stays GO
