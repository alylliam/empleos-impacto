"""Lista de fuentes del Radar.

Para agregar o quitar una fuente, edita esta lista (y su fila en la ficha técnica de Notion).
Campos:
  nombre   : nombre de la fuente (igual que en la ficha técnica)
  prefijo  : Company Unique ID (primera parte de la "ID única")
  empresa  : nombre que va en Empresa/Organización
  tipo     : Tipo de organización (nombre exacto de Notion; None en agregadores)
  vertical : lista de Vertical por defecto
  leer     : función que trae los avisos
  onu      : True = bloque ONU (solo en la corrida de la tarde)
"""
import plataformas as P
import sitios as S

ONG = "ONG / sin fines de lucro"
FUN = "Fundación / fondo filantrópico"
MUL = "Multilateral / Banco de Desarrollo"
ONU = "ONU"
INV = "Investigación / universidad"
EIM = "Empresa de impacto (B / social / cooperativa)"
EMP = "Empresa"

CLIMA, AGRO, NAT, FIN, DS = "Clima", "Agro", "Naturaleza", "Finanzas", "Desarrollo Social"


def F(nombre, prefijo, empresa, tipo, vertical, leer, **kw):
    d = dict(nombre=nombre, prefijo=prefijo, empresa=empresa, tipo=tipo, vertical=vertical, leer=leer)
    d.update(kw)
    return d


FUENTES = [
    # --- A. APIs y feeds ---
    F("Enveritas", "enveritas", "Enveritas", ONG, [AGRO], lambda: P.greenhouse("enveritas")),
    F("FSC International", "fsc", "FSC International", ONG, [NAT], lambda: P.personio("fsc")),
    F("Preferred by Nature", "pbn", "Preferred by Nature", ONG, [NAT], lambda: P.teamtailor("https://career.preferredbynature.org/jobs.json")),
    F("Agroecology Fund", "agroecology", "Agroecology Fund", FUN, [AGRO], lambda: P.wordpress("https://agroecologyfund.org/wp-json/wp/v2/jobs")),
    F("Solidaridad LATAM", "solidaridad", "Solidaridad LATAM", ONG, [AGRO], lambda: P.wordpress("https://solidaridadlatam.org/wp-json/wp/v2/posts?categories=122&per_page=30"), americas=True),
    F("IICA", "iica", "IICA", MUL, [AGRO], S.iica, americas=True),
    F("Kiwa", "kiwa", "Kiwa", EMP, [AGRO], S.kiwa),
    F("Sistema B", "sistemab", "Sistema B", ONG, [DS], lambda: P.greenhouse("blab")),
    F("Oxfam LAC", "oxfam-lac", "Oxfam LAC", ONG, [DS], S.oxfam_lac, americas=True),
    F("EcoVadis", "ecovadis", "EcoVadis", EMP, [CLIMA], lambda: P.smartrecruiters("ecovadis", "EcoVadis")),
    F("Assent", "assent", "Assent", EMP, [AGRO], lambda: P.smartrecruiters("assent", "Assent")),
    F("Sedex", "sedex", "Sedex", EMP, [DS], lambda: P.teamtailor("https://careers.sedex.com/jobs.json")),
    F("Prewave", "prewave", "Prewave", EMP, [AGRO], lambda: P.personio("prewave")),
    F("The Nature Conservancy", "tnc", "The Nature Conservancy", ONG, [NAT], lambda: P.workday("nature.wd108.myworkdayjobs.com", "nature", "ExternalCareers"), verificar_link=True),
    F("Pew Charitable Trusts", "pew", "Pew Charitable Trusts", FUN, [DS], lambda: P.workday("pewtrusts.wd5.myworkdayjobs.com", "pewtrusts", "TrustsExternal")),
    F("GGGI – Global Green Growth Institute", "gggi", "GGGI", MUL, [CLIMA], lambda: P.greenhouse("globalgreengrowthinstitute")),
    F("Conservation International", "ci", "Conservation International", ONG, [NAT], lambda: P.taleo_rss("https://phh.tbe.taleo.net/phh04/ats/servlet/Rss?org=CONSERVATION&cws=39")),
    F("Ashoka", "ashoka", "Ashoka", ONG, [DS], lambda: P.lever("ashoka")),
    F("IDRC – Centro Internacional de Investigaciones para el Desarrollo", "idrc", "IDRC", INV, [DS], lambda: P.taleo_rss("https://phg.tbe.taleo.net/phg02/ats/servlet/Rss?org=IDRC&cws=63")),
    F("IFPRI – International Food Policy Research Institute", "ifpri", "IFPRI", INV, [AGRO], lambda: P.taleo_rss("https://phf.tbe.taleo.net/phf04/ats/servlet/Rss?org=IFPRI&cws=43&WebPage=SRCHR&WebVersion=0&_rss_version=2")),
    F("WRI – World Resources Institute", "wri", "WRI", INV, [CLIMA], lambda: P.workday("wri.wd501.myworkdayjobs.com", "wri", "WRI")),
    F("MiracleFeet", "miraclefeet", "MiracleFeet", ONG, [DS], lambda: P.bamboohr("miraclefeet")),
    F("Thousand Currents", "tc", "Thousand Currents", FUN, [DS], lambda: P.bamboohr("thousandcurrents")),
    F("Sustainable Harvest International", "shi", "Sustainable Harvest International", ONG, [AGRO], lambda: P.bamboohr("sustainableharvest")),
    F("IISD", "iisd", "IISD", INV, [CLIMA], lambda: P.bamboohr("iisd")),
    F("GEM (Global Energy Monitor)", "gem", "Global Energy Monitor", INV, [CLIMA], lambda: P.bamboohr("globalenergymonitor")),
    F("Amazon Frontlines", "amazonfrontlines", "Amazon Frontlines", ONG, [NAT, CLIMA], lambda: P.bamboohr("amazonfrontlines"), americas=True),
    F("Climate Tracker América Latina", "climatetracker", "Climate Tracker América Latina", ONG, [CLIMA], lambda: P.wordpress("https://climatetrackerlatam.org/wp-json/wp/v2/oportunidades?per_page=20"), americas=True),
    F("Clean Air Task Force (CATF)", "catf", "Clean Air Task Force", ONG, [CLIMA], lambda: P.breezy("https://clean-air-task-force.breezy.hr/json")),
    F("CARDI", "cardi", "CARDI", INV, [AGRO], lambda: P.wordpress("https://www.cardi.org/wp-json/wp/v2/posts?categories=3&per_page=20"), americas=True),
    F("CARE USA", "care", "CARE USA", ONG, [DS], lambda: P.taleo_rss("https://phg.tbe.taleo.net/phg02/ats/servlet/Rss?org=CAREUSA&cws=52")),
    F("WWF (SmartRecruiters)", "wwf-smart", "WWF", ONG, [NAT], lambda: P.smartrecruiters("WorldWildlifeFundInc1"), clave="ref"),
    F("Ember", "ember", "Ember", ONG, [CLIMA], lambda: S.workable("ember-1")),
    F("Humanity & Inclusion", "hi", "Humanity & Inclusion", ONG, [DS], lambda: S.workable("hi-jobs")),
    F("Equality Now", "equalitynow", "Equality Now", ONG, [DS], lambda: P.bamboohr("equalitynow")),
    F("Teach For All", "teachforall", "Teach For All", ONG, [DS], lambda: P.greenhouse("teachforall")),
    F("Heifer International", "heifer", "Heifer International", ONG, [AGRO, DS], lambda: S.jobvite("heifer")),
    # Organizaciones remotas (14/12/2026, pedido de Lily)
    F("Wikimedia Foundation", "wikimedia", "Wikimedia Foundation", ONG, [DS], lambda: P.greenhouse("wikimedia")),
    F("350.org", "350org", "350.org", ONG, [CLIMA], lambda: P.bamboohr("350")),
    F("CPI – Climate Policy Initiative", "cpi", "Climate Policy Initiative", INV, [CLIMA, FIN], lambda: P.bamboohr("climatepolicy")),
    F("Vital Strategies", "vitalstrategies", "Vital Strategies", ONG, [DS], lambda: P.taleo_rss("https://phg.tbe.taleo.net/phg01/ats/servlet/Rss?org=VITASTRA&cws=37")),
    F("Global Fishing Watch", "gfw", "Global Fishing Watch", ONG, [NAT], lambda: P.greenhouse("globalfishingwatch")),
    F("GFI – Good Food Institute", "gfi", "Good Food Institute", ONG, [AGRO], lambda: P.greenhouse("thegoodfoodinstitute80")),
    F("Access Now", "accessnow", "Access Now", ONG, [DS], lambda: P.bamboohr("accessnow")),
    F("Open Contracting Partnership", "ocp", "Open Contracting Partnership", ONG, [DS], lambda: P.breezy("https://open-contracting-partnership.breezy.hr/json")),
    # Consultoras de desarrollo (15/12/2026, pedido de Lily)
    F("DT Global", "dtglobal", "DT Global", EMP, [DS], lambda: P.taleo_rss("https://lde.tbe.taleo.net/lde01/ats/servlet/Rss?org=URSAUS&cws=39")),
    F("Instiglio", "instiglio", "Instiglio", ONG, [DS], lambda: P.greenhouse("instiglio"), americas=True),
    F("Chemonics", "chemonics", "Chemonics", EMP, [DS], lambda: P.workday("chemonics.wd108.myworkdayjobs.com", "chemonics", "chemonics_careers")),
    # Mejora 4 (4/12/2026): más fundaciones, empresas de impacto, ONG e investigación
    F("Fundação Itaú", "itau", "Fundação Itaú", FUN, [DS], lambda: _itau(), pais="Brasil"),
    F("Fundación Avina", "avina", "Fundación Avina", FUN, [DS, NAT], lambda: P.bamboohr("avina"), americas=True),
    F("Open Society Foundations", "osf", "Open Society Foundations", FUN, [DS], lambda: P.workday("osfglobal.wd5.myworkdayjobs.com", "osfglobal", "OSF")),
    F("Ford Foundation", "ford", "Ford Foundation", FUN, [DS], lambda: P.workday("fordfoundation.wd1.myworkdayjobs.com", "fordfoundation", "FordFoundationCareerPage")),
    F("Luminate", "luminate", "Luminate", FUN, [DS], lambda: P.greenhouse("luminate")),
    F("Fondo Acción", "fondoaccion", "Fondo Acción", FUN, [NAT, DS], S.fondo_accion, pais="Colombia"),
    F("IPAM Amazônia", "ipam", "IPAM Amazônia", INV, [NAT, CLIMA], lambda: S.gupy("ipam"), pais="Brasil"),
    F("IDS – Instituto Democracia e Sustentabilidade", "idsbrasil", "IDS Brasil", INV, [CLIMA], S.ids_brasil, pais="Brasil"),
    F("re.green", "regreen", "re.green", EIM, [NAT], lambda: S.gupy("regreen"), pais="Brasil"),
    F("Cumplo", "cumplo", "Cumplo", EIM, [FIN], lambda: P.breezy("https://cumplo.breezy.hr/json")),
    F("Amazon Watch", "amazonwatch", "Amazon Watch", ONG, [NAT], lambda: P.bamboohr("amazonwatch")),
    F("Kiva", "kiva", "Kiva", ONG, [FIN], lambda: P.greenhouse("kivaorg")),
    F("Human Rights Watch", "hrw", "Human Rights Watch", ONG, [DS], lambda: P.greenhouse("humanrightswatch")),
    F("Watershed", "watershed", "Watershed", EMP, [CLIMA], lambda: P.ashby("watershed")),
    F("Sylvera", "sylvera", "Sylvera", EMP, [CLIMA], lambda: P.ashby("sylvera")),
    # Mejora 4, segunda tanda (4/12/2026): ONG locales
    F("FAS – Fundação Amazônia Sustentável", "fas", "Fundação Amazônia Sustentável (FAS)", ONG, [NAT, DS], lambda: S.factorial("https://fas-amazonia.factorialhr.com/"), pais="Brasil"),
    F("Idesam", "idesam", "Idesam", ONG, [NAT], lambda: S.factorial("https://idesam.factorialhr.com.br/"), pais="Brasil"),
    F("ISA – Instituto Socioambiental", "isa", "Instituto Socioambiental (ISA)", ONG, [NAT, DS], S.isa, pais="Brasil"),
    F("ICV – Instituto Centro de Vida", "icv", "Instituto Centro de Vida (ICV)", ONG, [NAT, AGRO], lambda: S.wp_convocatorias("https://www.icv.org.br/wp-json/wp/v2/posts?categories=1099&per_page=20", "Brasil"), pais="Brasil"),
    F("SPDA – Sociedad Peruana de Derecho Ambiental", "spda", "SPDA", ONG, [NAT], lambda: S.wp_convocatorias("https://spda.org.pe/wp-json/wp/v2/oportunidad_laboral?per_page=20", "Perú"), pais="Perú"),
    F("FCDS – Fundación para la Conservación y el Desarrollo Sostenible", "fcds", "FCDS", ONG, [NAT], S.fcds, pais="Colombia"),
    F("Fundación Natura Colombia", "naturacol", "Fundación Natura Colombia", ONG, [NAT], lambda: S.wp_convocatorias("https://natura.org.co/wp-json/wp/v2/posts?categories=45&per_page=20", "Colombia"), pais="Colombia"),
    F("Fundación ProAves", "proaves", "Fundación ProAves", ONG, [NAT], lambda: S.wp_convocatorias("https://www.proaves.org/wp-json/wp/v2/posts?categories=1483&per_page=20", "Colombia"), pais="Colombia"),
    F("Instituto Humboldt", "humboldt", "Instituto Humboldt", INV, [NAT], S.humboldt, pais="Colombia"),
    F("Endeavor", "endeavor", "Endeavor", ONG, [DS], lambda: P.teamtailor("https://endeavor.teamtailor.com/jobs.json")),
    F("Fundación Ciudad del Saber", "ciudaddelsaber", "Fundación Ciudad del Saber", FUN, [DS], lambda: P.bamboohr("fcds"), pais="Panamá"),
    F("matteria", "matteria", None, None, [], lambda: _matteria(), agregador=True),

    # --- B. HTML y sitemaps ---
    F("Fairtrade International", "fairtrade", "Fairtrade International", ONG, [AGRO], lambda: _fairtrade()),
    F("Volcafe", "volcafe", "Volcafe (ED&F Man)", EMP, [AGRO], S.volcafe),
    F("Control Union Chile", "controlunion", "Control Union Chile", EMP, [AGRO], S.control_union, pais="Chile"),
    F("Pegas con Sentido", "pegas", None, None, [], S.pegas, agregador=True),
    F("Ecocert", "ecocert", "Ecocert", EMP, [AGRO], S.ecocert),
    F("BID (IDB)", "bid", "BID (IDB)", MUL, [FIN], lambda: S.sitemap_successfactors("jobs.iadb.org", "MDY")),
    F("CIP – Centro Internacional de la Papa (CGIAR)", "cip", "CIP (CGIAR)", INV, [AGRO], lambda: S.zoho("https://cgiar.zohorecruit.com/jobs/CIP-Jobs")),
    F("Alliance Bioversity-CIAT", "ciat", "Alliance Bioversity-CIAT", INV, [AGRO], lambda: S.zoho("https://bioversityinternational.zohorecruit.eu/jobs/Careers")),
    F("IPA (Innovations for Poverty Action)", "ipa", "IPA (Innovations for Poverty Action)", INV, [DS], S.ipa),
    F("SIG (Spatial Informatics Group)", "sig", "SIG (Spatial Informatics Group)", EMP, [NAT], S.sig),
    F("Cosecha Partners", "cosecha", "Cosecha Partners", EIM, [AGRO], S.cosecha, americas=True),
    F("Prosper Global (ex Mercy Corps)", "prosper", "Prosper Global", ONG, [DS], lambda: S.jobvite("prosperglobal")),
    F("Rare", "rare", "Rare", ONG, [NAT], S.rare),
    F("Caribbean Climate-Smart Accelerator (CCSA)", "ccsa", "Caribbean Climate-Smart Accelerator", ONG, [CLIMA], S.ccsa, americas=True),
    F("CCCCC – Centro de Cambio Climático de la Comunidad del Caribe", "ccccc", "CCCCC (Caribbean Community Climate Change Centre)", MUL, [CLIMA],
      lambda: S.rss("https://caribbeanclimate.org/blog/category/opportunities-notices/careers/feed/"), americas=True),
    F("WWF-Brasil (Gupy)", "wwf-br", "WWF-Brasil", ONG, [NAT], lambda: S.gupy("wwfbrasil")),
    F("WWF México", "wwf-mx", "WWF México", ONG, [NAT], lambda: S.panda("https://www.wwf.org.mx/el_panda/convocatorias_y_bolsa_de_trabajo/", "https://www.wwf.org.mx/", "México")),
    F("WWF Perú", "wwf-pe", "WWF Perú", ONG, [NAT], lambda: S.panda("https://www.wwf.org.pe/wwf/convocatoriaconsultorias/", "https://www.wwf.org.pe/", "Perú")),
    F("WWF Paraguay", "wwf-py", "WWF Paraguay", ONG, [NAT], lambda: S.panda("https://www.wwf.org.py/informate/convocatorias/", "https://www.wwf.org.py/", "Paraguay")),
    F("WWF Chile", "wwf-cl", "WWF Chile", ONG, [NAT], lambda: S.panda("https://www.wwf.cl/quienes_somos/trabaja_con_nosotros/", "https://www.wwf.cl/", "Chile")),
    F("WWF Bolivia", "wwf-bo", "WWF Bolivia", ONG, [NAT], lambda: S.panda("https://www.wwf.org.bo/convocatorias_wwf_bolivia/", "https://www.wwf.org.bo/", "Bolivia")),
    F("J-PAL LAC", "jpal", "J-PAL LAC", INV, [DS], S.jpal),
    # Delegaciones de la UE en LATAM (17/12/2026, pedido de Lily). La empresa sale de cada aviso.
    F("EEAS – Delegaciones de la Unión Europea en LATAM", "eeas", "Delegación de la Unión Europea", MUL, [DS], S.eeas),
    # Universidades y centros de investigación (4/12/2026, pedido de Lily)
    F("CATIE – Centro Agronómico Tropical de Investigación y Enseñanza", "catie", "CATIE", INV, [AGRO, CLIMA, NAT],
      S.catie, pais="Costa Rica"),
    F("CIMMYT – Centro Internacional de Mejoramiento de Maíz y Trigo (CGIAR)", "cimmyt", "CIMMYT (CGIAR)", INV, [AGRO], lambda: S.workable("cimmyt-1")),

    # ONG de EE.UU. y Canadá con vacantes en LATAM (4/12/2026, pedido de Lily)
    F("FHI 360", "fhi360", "FHI 360", ONG, [DS], lambda: P.workday("fhi.wd1.myworkdayjobs.com", "fhi", "FHI_360_External_Career_Portal")),
    F("Ipas", "ipas", "Ipas", ONG, [DS], lambda: P.workday("ipas.wd5.myworkdayjobs.com", "ipas", "Ipas")),
    F("WUSC – World University Service of Canada", "wusc", "WUSC", ONG, [DS], lambda: P.bamboohr("wusc")),
    F("Cuso International", "cuso", "Cuso International", ONG, [DS], S.cuso),
    # Bienestar animal (4/12/2026, pedido de Lily). SGS se quitó el 15/12/2026: sus avisos eran
    # sobre todo inspección y monitoreo ambiental para minería e industria, no trabajo de impacto.
    F("Mercy For Animals", "mfa", "Mercy For Animals", ONG, [AGRO], lambda: P.greenhouse("mercyforanimals")),
    # ONG humanitarias y de desarrollo con oficinas en LATAM (19/12/2026, pedido de Lily)
    F("IRC – International Rescue Committee", "irc", "IRC (International Rescue Committee)", ONG, [DS], lambda: P.workday("theirc.wd1.myworkdayjobs.com", "theirc", "External_Careers")),
    F("Plan International", "plan", "Plan International", ONG, [DS], lambda: S.sitemap_successfactors("jobs.plan-international.org", "DMY")),
    F("NRC – Consejo Noruego para Refugiados", "nrc", "Consejo Noruego para Refugiados (NRC)", ONG, [DS], lambda: P.oracle_hcm("ekum.fa.em2.oraclecloud.com", "CX_2019")),
    F("CICR – Comité Internacional de la Cruz Roja", "cicr", "CICR (Comité Internacional de la Cruz Roja)", ONG, [DS], lambda: S.sitemap_successfactors("careers.icrc.org", "DMY")),
    F("PATH", "path", "PATH", ONG, [DS], lambda: P.workday("path.wd1.myworkdayjobs.com", "path", "External")),
    F("Habitat for Humanity International", "habitat", "Habitat for Humanity", ONG, [DS], lambda: P.workday("habitat.wd12.myworkdayjobs.com", "habitat", "External")),
    F("MSF – Médicos Sin Fronteras", "msf", "Médicos Sin Fronteras (MSF)", ONG, [DS], lambda: P.recruitee(["msf", "medecinssansfrontiereswaca"])),
    F("TECHO", "techo", "TECHO", ONG, [DS], lambda: P.wordpress("https://techo.org/wp-json/wp/v2/talento-techo?per_page=20"), americas=True),
    # UKG: solo las vacantes destacadas (decisión de Lily, 21/12/2026; ver P.ultipro)
    F("PADF – Fundación Panamericana para el Desarrollo", "padf", "PADF (Fundación Panamericana para el Desarrollo)", ONG, [DS], lambda: P.ultipro("https://recruiting.ultipro.com/PAN1010PADF/JobBoard/6653db0e-77c4-4ff9-873d-4746a2327353"), americas=True),
    F("TechnoServe", "technoserve", "TechnoServe", ONG, [AGRO, DS], lambda: P.ultipro("https://recruiting.ultipro.com/TEC1006TESER/JobBoard/18180d88-ced0-4361-bd09-d5eef66dab24")),
    F("Rainforest Alliance", "rainforest", "Rainforest Alliance", ONG, [AGRO, NAT], lambda: P.ultipro("https://recruiting.ultipro.com/RAI1015FORES/JobBoard/82609d43-a7fe-4523-abd0-0237b1a37596")),
    F("HIAS", "hias", "HIAS", ONG, [DS], lambda: P.clearcompany("3fc09a8a-81c3-bc36-68b7-85c7db454e52")),
    # Su sitio bloquea robots (Cloudflare), pero publican en Oracle, que se lee directo (19/12/2026)
    F("Save the Children", "stc", "Save the Children", ONG, [DS], lambda: P.oracle_hcm("hcri.fa.em2.oraclecloud.com", "CX_1")),
    F("CRS – Catholic Relief Services", "crs", "CRS (Catholic Relief Services)", ONG, [DS, AGRO], lambda: P.oracle_hcm("eipn.fa.us2.oraclecloud.com", "CX_1")),
    # Revisión de fuentes manuales y por revisar (21/12/2026, decisión de Lily)
    F("GOAL Honduras", "goal", "GOAL Honduras", ONG, [DS], lambda: _goal()),
    F("Hivos", "hivos", "Hivos", ONG, [DS], lambda: P.bamboohr("hivos")),
    # Empleabilidad de adultos (22/12/2026, pedido de Lily)
    F("Generation", "generation", "Generation", ONG, [DS], lambda: P.bamboohr("generation")),
    # Selva tropical y pueblos indígenas, oficinas en Perú (22/12/2026, pedido de Lily)
    F("Cool Earth", "coolearth", "Cool Earth", ONG, [NAT, CLIMA], lambda: S.workable("cool-earth")),
    # Finanzas de impacto (28/12/2026, tanda con Lily)
    F("Fundación Capital", "fundacioncapital", "Fundación Capital", ONG, [FIN, DS], lambda: S.zoho("https://fundacioncapital.zohorecruit.com/jobs/Careers")),
    F("Finance in Motion", "financeinmotion", "Finance in Motion", EMP, [FIN, CLIMA], lambda: P.hibob("financeinmotion")),
    F("BlueOrchard", "blueorchard", "BlueOrchard", EMP, [FIN], lambda: P.bamboohr("blueorchard")),
    F("Oikocredit", "oikocredit", "Oikocredit", EIM, [FIN, AGRO], lambda: P.teamtailor("https://jobs.oikocredit.coop/jobs.json")),
    F("Triple Jump", "triplejump", "Triple Jump", EMP, [FIN], lambda: P.recruitee("triplejump")),
    # Océanos, oficinas en Belice, Brasil, Chile, México y Perú (29/12/2026, encontrada por la Bandeja, OK de Lily)
    F("Oceana", "oceana", "Oceana", ONG, [NAT], lambda: P.adp("c636b4b1-9b8d-4e27-a0d2-6cdea1e0fdc6")),
    # ONG y think tanks europeos (29/12/2026, tanda con Lily)
    F("HALO Trust", "halotrust", "The HALO Trust", ONG, [DS], lambda: S.workable("the-halo-trust")),
    F("Helvetas", "helvetas", "Helvetas", ONG, [DS, AGRO], S.helvetas),
    F("HelpAge International", "helpage", "HelpAge International", ONG, [DS], S.helpage),
    F("GI-TOC (Global Initiative Against Transnational Organized Crime)", "gitoc", "GI-TOC", INV, [DS], lambda: P.bamboohr("globalinitiative")),
    F("Swisscontact", "swisscontact", "Swisscontact", FUN, [DS, AGRO], S.swisscontact),
    F("International IDEA", "idea", "International IDEA", MUL, [DS], lambda: P.teamtailor("https://careers.idea.int/jobs.json")),
    F("Malteser International", "malteser", "Malteser International", ONG, [DS], S.malteser),
    F("Ayuda en Acción", "ayudaenaccion", "Ayuda en Acción", ONG, [DS], lambda: S.talentclue("9d611307a3f84cc7d07d2cd458b55b24")),
    F("Proforest", "proforest", "Proforest", ONG, [AGRO, NAT], S.proforest),
    F("Peace Brigades International (PBI)", "pbi", "Peace Brigades International (PBI)", ONG, [DS], S.pbi),
    F("Entreculturas", "entreculturas", "Entreculturas", ONG, [DS], S.entreculturas),
    F("Trócaire", "trocaire", "Trócaire", ONG, [DS], lambda: S.workable("trocaire")),
    F("International Crisis Group", "crisisgroup", "International Crisis Group", INV, [DS], lambda: P.recruitee("crisisgroup")),
    F("IWPR", "iwpr", "IWPR (Institute for War & Peace Reporting)", INV, [DS], lambda: _iwpr()),
    F("Humane World for Animals (ex Humane Society International)", "humaneworld", "Humane World for Animals", ONG, [AGRO], lambda: P.dayforce("humaneworld")),
    F("Oxfam Internacional (Secretariado)", "oxfam-int", "Oxfam Internacional", ONG, [DS], S.oxfam_int),
    F("Compañeros en Salud (Partners In Health México)", "ces", "Compañeros en Salud", ONG, [DS], S.companeros_salud, pais="México"),
    F("Aldeas Infantiles SOS Colombia", "aldeas-co", "Aldeas Infantiles SOS Colombia", ONG, [DS], S.aldeas_colombia, pais="Colombia"),
    F("Aldeas Infantiles SOS México", "aldeas-mx", "Aldeas Infantiles SOS México", ONG, [DS], S.aldeas_mexico, pais="México"),
    F("Aldeas Infantiles SOS Uruguay", "aldeas-uy", "Aldeas Infantiles SOS Uruguay", ONG, [DS], lambda: S.hiringroom("aldeasinfantilesuy", "Uruguay"), pais="Uruguay"),
    # Organizaciones remotas y con oficinas en LATAM (29/12/2026, tanda con Lily)
    F("GiveDirectly", "givedirectly", "GiveDirectly", ONG, [DS], lambda: P.greenhouse("givedirectly")),
    F("WITNESS", "witness", "WITNESS", ONG, [DS], lambda: P.bamboohr("witness")),
    F("Terraformation", "terraformation", "Terraformation", EMP, [NAT, CLIMA], lambda: P.lever("Terraformation")),
    F("ClimateWorks Foundation", "climateworks", "ClimateWorks Foundation", FUN, [CLIMA], lambda: S.workable("489687")),
    F("Co-Impact", "coimpact", "Co-Impact", FUN, [DS], lambda: P.jobsoid("co-impact")),
    F("HOT (Humanitarian OpenStreetMap Team)", "hotosm", "Humanitarian OpenStreetMap Team (HOT)", ONG, [DS, CLIMA], lambda: P.bamboohr("hotosm")),
    F("GAIA (Global Alliance for Incinerator Alternatives)", "gaia", "GAIA", ONG, [CLIMA, NAT], S.gaia),
    F("Rethink Priorities", "rethink", "Rethink Priorities", INV, [DS, AGRO], lambda: P.pinpoint("careers.rethinkpriorities.org")),
    F("ICCT (International Council on Clean Transportation)", "icct", "ICCT", INV, [CLIMA], lambda: P.bamboohr("icct")),
    F("Blue Ventures", "blueventures", "Blue Ventures", ONG, [NAT], lambda: P.teamtailor("https://careers.blueventures.org/jobs.json")),
    F("EarthRights International", "earthrights", "EarthRights International", ONG, [NAT, DS], lambda: P.bamboohr("earthrightsinternational")),

    # --- C. ONU (solo en la tarde) ---
    F("ONU (careers.un.org)", "onu", "Naciones Unidas", ONU, [DS], S.onu, onu=True),
    F("UNICEF", "unicef", "UNICEF", ONU, [DS], S.unicef, onu=True),
    F("UN Women", "unwomen", "ONU Mujeres", ONU, [DS], lambda: P.oracle_hcm("estm.fa.em2.oraclecloud.com", "CX_1001"), onu=True),
    F("PNUD (UNDP)", "pnud", "PNUD (UNDP)", ONU, [DS], lambda: P.oracle_hcm("estm.fa.em2.oraclecloud.com", "CX_1"), onu=True),
    F("UNESCO", "unesco", "UNESCO", ONU, [DS], lambda: S.sitemap_successfactors("careers.unesco.org", "DMY"), onu=True),
    F("OIM (IOM)", "oim", "OIM (IOM)", ONU, [DS], lambda: P.oracle_hcm("fa-evlj-saasfaprod1.fa.ocs.oraclecloud.com", "CX_1001"), onu=True),
    F("WMO – Organización Meteorológica Mundial", "wmo", "OMM (WMO)", ONU, [CLIMA], lambda: P.oracle_hcm("estm.fa.em2.oraclecloud.com", "CX_5001"), onu=True),
    F("FAO", "fao", "FAO", ONU, [AGRO], S.fao, onu=True),
    # Multilaterales (16/12/2026, pedido de Lily). El PMA usa Workday: se lee desde la Mac (bloqueadas.py)
    F("PMA – Programa Mundial de Alimentos (WFP)", "pma", "PMA (WFP)", ONU, [AGRO], lambda: P.workday("wfp.wd3.myworkdayjobs.com", "wfp", "job_openings"), onu=True),
    F("OIT – Organización Internacional del Trabajo", "oit", "OIT", ONU, [DS], lambda: S.sitemap_successfactors("jobs.ilo.org", "DMY"), onu=True),
]


def _itau():
    # La bolsa de Fundação Itaú trae a veces avisos de OCA (empresa de tarjetas del banco en Uruguay): no son de la fundación.
    return [a for a in S.gupy("fundacaoitau") + S.gupy("itausocial") if not (a["titulo"] or "").upper().startswith("OCA")]


def _goal():
    # GOAL Honduras también lleva los puestos de Venezuela. "La Paz" y "Valle" son departamentos de Honduras: sin esto salían como Bolivia.
    import re
    out = P.greenhouse("goalhonduras")
    for a in out:
        a["paises"] = ["Venezuela" if re.search(r"Venezuela|Caracas|Tucupita", a["ubicacion"] or "") else "Honduras"]
    return out


def _iwpr():
    # Los avisos del equipo de México vienen sin lugar: son consultorías para medios de América Latina. "Test Job" es una prueba suya.
    d = {str(j["id"]): j.get("departmentLabel") for j in P.bajar_json("https://iwpr.bamboohr.com/careers/list").get("result", [])}
    out = [a for a in P.bamboohr("iwpr") if not (a["titulo"] or "").lower().startswith("test job")]
    for a in out:
        if not a["ubicacion"].strip() and d.get(a["id"]) == "Mexico":
            a["ubicacion"] = "América Latina"
    return out


def _fairtrade():
    import re
    from util import bajar, texto
    t = bajar("https://fairtrade-portal.rexx-recruitment.com/")
    out, vistos = [], set()
    for m in re.finditer(r'href="(https://fairtrade-portal\.rexx-recruitment\.com/[^"]*-j(\d+)\.html)"[^>]*>(.*?)</a>(.*?)joboffer_informations joboffer_box">(.*?)</div>', t, re.S):
        if m.group(2) in vistos:
            continue
        vistos.add(m.group(2))
        out.append({"id": m.group(2), "titulo": texto(m.group(3)), "url": m.group(1), "ubicacion": texto(m.group(5)),
                    "publicado": None, "cierre": None, "descripcion": ""})
    return out


def _matteria():
    """Consultora de selección (Teamtailor). El título trae la organización al final: "Cargo - Organización"."""
    import re
    out = []
    for a in P.teamtailor("https://jobs.matteria.co/jobs.json"):
        m = re.match(r"^(.*\S)\s+[-–]\s+([^-–]+)$", (a["titulo"] or "").strip())
        if m:
            a["titulo"], a["empresa"] = m.group(1).strip(), m.group(2).strip()
        out.append(a)
    return out


# Prefijos antiguos que aparecen en Notion para la misma fuente (para no duplicar).
ALIAS_PREFIJO = {
    "undp": "pnud", "nature": "tnc", "un": "onu", "worldwildlifefundinc1": "wwf-smart", "wwf": "wwf-smart",
    "omm": "wmo", "onumujeres": "unwomen", "un-women": "unwomen", "iom": "oim", "sistema-b": "sistemab", "blab": "sistemab",
    "jpal-lac": "jpal", "cgiar": "cip", "wwfbr": "wwf-br", "fairtrade-int": "fairtrade",
}
