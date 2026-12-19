"""Fuentes que se leen desde la Mac (tarea local "fuentes-desde-la-mac", lunes y jueves).
- WWF y CBF bloquean a los servidores de GitHub (403, probado el 4/12/2026).
- Pew, Open Society, Ford, FHI 360, Ipas, Chemonics (desde el 15/12/2026) y el PMA (desde el 16/12/2026) usan Workday, que corta a GitHub con 429 (fallaban 6 a 9 de
  cada 10 corridas en la semana al 11/12/2026). Desde la Mac se leyeron las 5 sin fallas el 12/12/2026.
- IRC y PATH (desde el 19/12/2026): Workday les responde 429 a GitHub desde el primer día (probar-fuentes.yml).
El Radar de GitHub las sigue intentando; el resumen semanal no las cuenta como caídas.
"""
FUENTES_MAC = ["wwf-mx", "wwf-py", "wwf-cl",                  # prefijos de fuentes.py
               "pew", "osf", "ford", "fhi360", "ipas", "chemonics", "pma", "irc", "path"]
PAGINAS_MAC = ["Caribbean Biodiversity Fund (CBF)"]           # nombres de vigilancia.py
NOMBRES_MAC = ["WWF México", "WWF Paraguay", "WWF Chile",
               "Pew Charitable Trusts", "Open Society Foundations", "Ford Foundation", "FHI 360", "Ipas", "Chemonics", "PMA – Programa Mundial de Alimentos (WFP)",
               "IRC – International Rescue Committee", "PATH"] + PAGINAS_MAC
