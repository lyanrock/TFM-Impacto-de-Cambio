# test_recommender.py

from impact_ai.impact_recommender import recommend_from_function, recommend_from_table

print("\n=== PRUEBA 1: Cambió la función 'liquida_consumo' ===")
mods1 = recommend_from_function("liquida_consumo")
print(mods1)

print("\n=== PRUEBA 2: Cambió la tabla 'fac_enc' ===")
mods2 = recommend_from_table("fac_enc")
print(mods2)
