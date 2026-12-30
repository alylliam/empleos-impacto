"""Pruebas de los lectores sumados el 21/12/2026, sin conexión (se reemplaza la descarga por datos de ejemplo)."""
import json
import unittest
from unittest import mock

import calidad
import fuentes
import plataformas as P
import radar
import sitios as S
from util import FalloFuente

UKG = ('<script>x({ initialFeaturedOpportunities: [{"Id":"abc","Title":"Gerente, Panamá","RequisitionNumber":"G1","PostedDate":"2026-12-21T21:54:22Z",'
       '"BriefDescription":"Resumen","JobLocationType":1,"Locations":[{"Address":{"City":"N/A","Country":{"Code":"PAN","Name":"Panama"}}}]}],\n pageSize: 50 })</script>')


class UltiproTest(unittest.TestCase):
    def test_lee_las_destacadas_sin_usar_la_ruta_prohibida(self):
        with mock.patch.object(P, "bajar", return_value=UKG) as b:
            a = P.ultipro("https://recruiting.ultipro.com/X/JobBoard/1")[0]
        self.assertEqual((a["id"], a["titulo"], a["ubicacion"]), ("G1", "Gerente, Panamá", "Panama"))
        self.assertTrue(a["url"].endswith("/JobBoard/1/OpportunityDetail?opportunityId=abc"))
        self.assertNotIn("JobBoardView", " ".join(str(c) for c in b.call_args_list) + a["url"])

    def test_sin_destacadas_no_es_falla_y_un_cambio_de_diseno_si(self):
        with mock.patch.object(P, "bajar", return_value="initialFeaturedOpportunities: [],"):
            self.assertEqual(P.ultipro("https://x/1"), [])
        with mock.patch.object(P, "bajar", return_value="<html></html>"), self.assertRaises(FalloFuente):
            P.ultipro("https://x/1")


class DayforceTest(unittest.TestCase):
    def test_pide_todas_las_paginas(self):
        def aviso(n):
            return {"jobPostingId": n, "jobTitle": "Analista", "jobDescription": "Texto", "postingStartTimestampUTC": "2026-12-03T05:00:00+00:00",
                    "postingLocations": [{"formattedAddress": "Costa Rica", "isoCountryCode": "CR"}]}
        paginas = ['{"csrfToken":"t"}', json.dumps({"maxCount": 2, "jobPostings": [aviso(1)]}), json.dumps({"maxCount": 2, "jobPostings": [aviso(2)]})]
        with mock.patch.object(P, "_sesion", return_value=mock.Mock(side_effect=paginas)):
            out = P.dayforce("empresa")
        self.assertEqual([a["id"] for a in out], ["1", "2"])
        self.assertEqual(out[0]["paises"], ["Costa Rica"])


class OxfamTest(unittest.TestCase):
    PAGINA = ('<form id="formVacancySearch"><input name="__RequestVerificationToken" type="hidden" value="t" /></form>'
              'InitialiseVacancySearch(true, 25,false,RootURL, cid, -118817);')

    def leer(self, *respuestas):
        with mock.patch.object(S, "_sesion", return_value=mock.Mock(side_effect=[self.PAGINA, *respuestas])):
            return S.oxfam_int()

    def test_lee_fechas_y_lugar_global(self):
        a = self.leer('{"OK":true,"Count":1}', json.dumps({"OK": True, "Data": [{
            "VacancyID": "9", "VacancyTitle": "PM", "ApplyLink": "https://x/9", "StartDate": "08/12/2026", "ExpiryDate": "22/12/2026",
            "Location": "Any location where Oxfam International is registered", "JobDescription": "Texto"}]}))[0]
        self.assertEqual((a["publicado"], a["cierre"], a["ubicacion"]), ("2026-12-08", "2026-12-22", "Global"))

    def test_cero_vacantes_no_es_falla_y_un_error_si(self):
        self.assertEqual(self.leer('{"OK":true,"Count":0}'), [])
        with self.assertRaises(FalloFuente):
            self.leer('{"OK":false}')


class PaisTest(unittest.TestCase):
    def test_goal_la_paz_es_honduras(self):
        avisos = [{"ubicacion": u} for u in ("La Paz, Comayagua", "San Lorenzo, Valle", "Caracas, Venezuela ")]
        with mock.patch.object(P, "greenhouse", return_value=avisos):
            self.assertEqual([a["paises"] for a in fuentes._goal()], [["Honduras"], ["Honduras"], ["Venezuela"]])

    def test_iwpr_deja_fuera_la_prueba_y_ubica_al_equipo_de_mexico(self):
        with mock.patch.object(P, "bajar_json", return_value={"result": [{"id": 1, "departmentLabel": "Mexico"}, {"id": 2}]}), \
                mock.patch.object(P, "bamboohr", return_value=[{"id": "1", "titulo": "Tutor", "ubicacion": ""}, {"id": "2", "titulo": "Test Job 1", "ubicacion": ""}]):
            self.assertEqual([(a["id"], a["ubicacion"]) for a in fuentes._iwpr()], [("1", "América Latina")])


class IdealistTest(unittest.TestCase):
    """Compañeros en Salud: Idealist solo sirve para comprobar; su link nunca se publica (Lily, 22/12/2026)."""
    RAIZ = "https://companerosensalud.mx"

    def bajar(self, url, **_):
        if url.endswith("/es/vacantes"):
            return "".join('<a class="arrow-link" href="/es/%s">Cargo %s</a>' % (x, x) for x in ("activa", "cerrada", "bloqueada"))
        if url.startswith(self.RAIZ):
            return '<p>Texto</p><a href=" https://ideali.st/%s\xa0">Postular</a>' % url.rsplit("/", 1)[1]
        if url.endswith("activa"):
            return '<script>{"@type": "JobPosting", "validThrough": "2027-01-06"}</script>'
        raise FalloFuente("HTTP %s (%s)" % (404 if url.endswith("cerrada") else 403, url))

    def test_copia_el_cierre_deja_fuera_la_cerrada_y_avisa_si_no_pudo(self):
        with mock.patch.object(P, "bajar", self.bajar), mock.patch.object(S, "bajar", self.bajar):
            out = S.companeros_salud()
        self.assertEqual([(a["id"], a["cierre"], bool(a.get("nota_radar"))) for a in out], [("activa", "2027-01-06", False), ("bloqueada", None, True)])
        self.assertTrue(all(a["url"].startswith(self.RAIZ) for a in out))

    def test_la_revision_diaria_ve_la_publicada_que_ya_cerro(self):
        with mock.patch.object(P, "bajar", self.bajar), mock.patch.object(calidad, "bajar", self.bajar), mock.patch.object(calidad, "estado_http", return_value=200):
            a, c = (calidad.mirar_pagina(self.RAIZ + "/es/" + x) for x in ("activa", "cerrada"))
        self.assertEqual((a["cierre_en_pagina"], a["dice_cerrada"]), ("2027-01-06", None))
        self.assertIn("ya no existe", c["dice_cerrada"])

    def test_sin_boton_o_con_varios_avisos_no_dice_nada(self):
        self.assertIsNone(P.aviso_idealist('<a href="https://www.idealist.org/es/ong/x">Idealist</a>'))
        self.assertIsNone(P.aviso_idealist('<a href="https://ideali.st/a">1</a><a href="https://ideali.st/b">2</a>'))


class AldeasTest(unittest.TestCase):
    ID = "e0a03a14-467b-439f-979b-3a0dd7a43350"

    def test_colombia_trae_lugar_y_cierre(self):
        h = ('<h2>Publicamos nuestras convocatorias activas en esta sección:</h2><h2>Facilitador(a)</h2><p>Lugar de trabajo:&nbsp;Medellín</p>'
             '<p>Fecha límite de aplicación: jueves, 31 de diciembre de 2026.</p><a href="/getmedia/%s/a.pdf">aquí</a><h2>&nbsp;</h2>' % self.ID)
        with mock.patch.object(S, "bajar", return_value=h):
            out = S.aldeas_colombia()
        self.assertEqual([(a["id"], a["ubicacion"], a["cierre"]) for a in out], [(self.ID, "Medellín, Colombia", "2026-12-31")])

    def test_mexico_no_toma_otros_pdf_de_la_pagina(self):
        h = '<h5>Vacantes disponibles</h5><ul><li><a href="/getmedia/%s/t.pdf">Consultoría</a></li></ul><a href="/getmedia/%s/aviso.pdf">Privacidad</a>' % (self.ID, self.ID)
        with mock.patch.object(S, "bajar", return_value=h):
            self.assertEqual([a["titulo"] for a in S.aldeas_mexico()], ["Consultoría"])


class HibobTest(unittest.TestCase):
    def test_lee_lugar_modalidad_y_fecha(self):
        d = {"jobAdDetails": [
            {"id": "a", "title": "Analista", "country": "Brazil", "workspaceTypeId": "on_site", "publishedAt": "2026-12-18T16:59:37Z", "description": "Texto",
             "postingLocations": [{"city": "Rio de Janeiro", "country": "Brazil"}]},
            {"id": "b", "title": "Oficial", "country": "Colombia", "workspaceTypeId": "hybrid", "publishedAt": None, "postingLocations": []}]}
        with mock.patch.object(P, "bajar_json", return_value=d):
            a, b = P.hibob("x")
        self.assertEqual((a["ubicacion"], a["publicado"], a["descripcion"]), ("Rio de Janeiro, Brazil", "2026-12-18", "Texto"))
        self.assertEqual((b["ubicacion"], b["url"]), ("Colombia (hybrid)", "https://x.careers.hibob.com/jobs/b"))

    def test_un_cambio_de_respuesta_es_falla(self):
        with mock.patch.object(P, "bajar_json", return_value={}), self.assertRaises(FalloFuente):
            P.hibob("x")


class AdpTest(unittest.TestCase):
    @staticmethod
    def _aviso(id_, titulo, lugar):
        return {"requisitionTitle": titulo, "requisitionLocations": [{"nameCode": {"shortName": lugar}}],
                "customFieldGroup": {"stringFields": [{"nameCode": {"codeValue": "ExternalJobID"}, "stringValue": id_}],
                                     "dateFields": [{"nameCode": {"codeValue": "PostingDate"}, "dateValue": "2026-12-23T16:14Z"}]}}

    def test_lee_todas_las_paginas_y_el_cierre_del_aviso(self):
        paginas = [{"meta": {"totalNumber": 2}, "jobRequisitions": [self._aviso("1", "Directora", "City of Belmopan, Belize, BZ")]},
                   {"meta": {"totalNumber": 2}, "jobRequisitions": [self._aviso("2", "Analista", "Remote, Chile, CL")]},
                   {"requisitionDescription": "<p>%s</p><p>Please apply by January 11, 2027</p>" % ("texto " * 3000)}]
        with mock.patch.object(P, "bajar_json", side_effect=paginas) as pedir:
            a, b = P.adp("x")
            self.assertEqual([c.args[0].rsplit("=", 1)[1] for c in pedir.call_args_list], ["1", "2"])
            self.assertEqual((radar.ubicar(a)[0], a["publicado"], a["remoto"], b["remoto"]), (["Belice"], "2026-12-23", False, True))
            a.pop("detalle")(a)
        self.assertEqual(a["cierre"], "2027-01-11")
        self.assertIn("jobId=1&", a["url"])

    def test_un_cambio_de_respuesta_es_falla(self):
        with mock.patch.object(P, "bajar_json", return_value={}), self.assertRaises(FalloFuente):
            P.adp("x")


class ZohoTest(unittest.TestCase):
    def test_sin_texto_en_la_lista_lo_lee_en_el_aviso(self):
        lista = '<input value="[{&quot;id&quot;:&quot;1&quot;,&quot;Posting_Title&quot;:&quot;Consultor&quot;,&quot;Remote_Job&quot;:true}]" id="jobs">'
        aviso = r"""var jobs = JSON.parse('[{\x22Job_Description\x22:\x22<p>Remoto \\\x22Latinoam\u00e9rica\\\x22<\\\/p>\\n\x22,\x22Date_Opened\x22:\x222026\-09\-15\x22}]');"""
        with mock.patch.object(S, "bajar", side_effect=[lista, aviso]):
            a = S.zoho("https://x/jobs/Careers")[0]
            self.assertEqual(radar.ubicar(a), ([], "remoto"))
            a.pop("detalle")(a)
        self.assertEqual((a["descripcion"].strip(), a["publicado"]), ('Remoto "Latinoamérica"', "2026-09-15"))


class EuropeasTest(unittest.TestCase):
    """ONG europeas con portal propio (29/12/2026)."""

    def test_helvetas_lee_fecha_y_lugar(self):
        pagina = """<div class="js-filter-form"></div><div class="listteaser listteaser--job"><span class="text-primary"> HONDURAS: Duyure </span>
            <span class="text-grey"> 23. diciembre 2026 </span><a href="/es/honduras/empleos/Tecnico/a-WASH_job_15572"> Técnico/a WASH </a></div>"""
        vacia = "Actualmente no hay vacantes."
        with mock.patch.object(S, "bajar", side_effect=lambda u: pagina if "honduras" in u else vacia):
            a, = S.helvetas()
        self.assertEqual((a["id"], a["titulo"], a["paises"], a["publicado"]), ("15572", "Técnico/a WASH", ["Honduras"], "2026-12-23"))
        with mock.patch.object(S, "bajar", return_value="otra página"), self.assertRaises(FalloFuente):
            S.helvetas()

    def test_helpage_lee_lugar_y_cierre(self):
        pagina = """<section class="card-listing"><article><a href="https://www.helpage.org/vacancy/pm/" class="card-link">Project Manager</a>
            <li class="x"><span>Location </span>Latin America</li><li class="x"><span>Closing date </span>08/01/2027</li></article>"""
        with mock.patch.object(S, "bajar", return_value=pagina):
            a, = S.helpage()
        self.assertEqual((a["id"], a["ubicacion"], a["cierre"]), ("pm", "Latin America", "2027-01-08"))

    def test_malteser_lee_el_pais(self):
        pagina = """<tr role="row"><a href="de/job-offer-list/job-detail/Nurse-9.html">Nurse</a><p>National Position</p><p>America</p><p>Colombia</p></tr>"""
        with mock.patch.object(S, "bajar", return_value=pagina):
            a, = S.malteser()
        self.assertEqual((a["id"], a["ubicacion"], radar.ubicar(a)[0]), ("9", "America, Colombia", ["Colombia"]))

    def test_swisscontact_aviso_en_pdf(self):
        fila = """<a target="_blank" href="https://www.swisscontact.org/x/TDR%20Cafe.pdf"><span class="item--location">Colombia, Colombia</span>
            <div class="joblist__item--title">Psicosocial</div></a>"""
        with mock.patch.object(S, "bajar_json", return_value={"results": fila, "pageCount": 1}):
            a, = S.swisscontact()
        self.assertEqual((a["id"], a["titulo"], a["ubicacion"]), ("TDR Cafe.pdf", "Psicosocial", "Colombia, Colombia"))
        self.assertIn("PDF", a["nota_radar"])
        with mock.patch.object(S, "bajar_json", return_value={"results": "", "pageCount": 2}), self.assertRaises(FalloFuente):
            S.swisscontact()

    def test_talentclue_no_pide_los_avisos_viejos(self):
        fila = """<tr class="odd"><td><a href="https://careers.talentclue.com/es/node/%d/4590/modal">Puesto</a></td><td>X</td>
            <td>Lima</td><td>-</td><td>Perú</td><td>Y</td> </tr>"""
        pedidos = []

        def bajar(u):
            if "jsoffers" in u:
                return "company-jobs-widget-table" + "".join(fila % n for n in (10, 30, 20))
            pedidos.append(u)
            return '"datePosted":"%s"' % (S.hoy().isoformat() if "/30/" in u else "2020-01-01")
        with mock.patch.object(S, "bajar", side_effect=bajar), mock.patch.object(S, "PAUSA_TALENTCLUE", 0):
            avisos = S.talentclue("abc")
            for a in avisos:
                a["detalle"](a)
        self.assertEqual([(a["id"], a["publicado"]) for a in avisos], [("30", S.hoy().isoformat()), ("20", "2020-01-01"), ("10", "2020-01-01")])
        self.assertEqual((len(pedidos), avisos[0]["ubicacion"]), (2, "Lima, Perú"))

    def test_pbi_sin_voluntariado(self):
        fila = """<div class="views-row"><time datetime="2026-12-29T17:04:01+00:00"></time><h4 class="x"><a href="https://peacebrigades.org/en/publications/%s">%s</a></h4>
            <p>Based in PBI's Office in CDMX</p></div>"""
        pagina = "view-publications-listing" + fila % ("gso", "Vacancy: Security Officer") + fila % ("v", "Field Volunteering | PBI Guatemala")
        with mock.patch.object(S, "bajar", return_value=pagina):
            a, = S.pbi()
        self.assertEqual((a["titulo"], a["publicado"], radar.ubicar(a)[0]), ("Security Officer", "2026-12-29", ["México"]))

    def test_entreculturas_salta_los_vencidos(self):
        aviso = """<div class="wp-block-theme-blocks-accordion" data-expiration-date="%s"><h4 class="accordion-toggle">Técnica en Paraguay</h4>
            <a href="https://entreculturas.factorial.es/job_posting/%d">Inscríbete</a></div>"""
        with mock.patch.object(S, "bajar", return_value="Ofertas de empleo" + aviso % ("2020-01-01T00:00:00", 1) + aviso % ("2999-01-01T00:00:00", 2)):
            a, = S.entreculturas()
        self.assertEqual((a["id"], a["cierre"], radar.ubicar(a)[0]), ("2", "2999-01-01", ["Paraguay"]))

    def test_proforest_lee_el_lugar(self):
        pagina = """Ofertas de empleo<div class="record"><h3><a href="/es/quienes-somos/unete-a-nuestro-equipo/article/analista/">Analista</a></h3>
            <strong>Bogotá, Colombia</strong></div>"""
        with mock.patch.object(S, "bajar", return_value=pagina):
            a, = S.proforest()
        self.assertEqual((a["id"], a["ubicacion"]), ("analista", "Bogotá, Colombia"))
        with mock.patch.object(S, "bajar", return_value="otra"), self.assertRaises(FalloFuente):
            S.proforest()


class TandaRemotasTest(unittest.TestCase):
    def test_bamboohr_reconoce_la_remota_sin_lugar(self):
        lista = {"result": [{"id": "67", "jobOpeningName": "Senior Manager", "location": {"city": None}, "atsLocation": {"country": None},
                             "isRemote": None, "locationType": "1"},
                            {"id": "68", "jobOpeningName": "Analyst", "location": {"city": "Berlin"}, "isRemote": None, "locationType": "0"}]}
        with mock.patch.object(P, "bajar_json", return_value=lista):
            a, b = P.bamboohr("witness")
        self.assertEqual((a["remoto"], radar.ubicar(a)), (True, ([], "remoto")))
        self.assertEqual((b["remoto"], b["ubicacion"]), (False, "Berlin"))

    def test_pinpoint_remota_figura_en_la_sede(self):
        d = {"data": [{"id": "6", "title": "Campaigner", "url": "https://x/en/postings/a", "workplace_type": "remote", "benefits": None,
                       "deadline_at": "2027-01-04T23:59:59-05:00", "description": "<div>Texto</div>", "location": {"city": "Washington", "province": "DC"}}]}
        with mock.patch.object(P, "bajar_json", return_value=d):
            a, = P.pinpoint("x")
        self.assertEqual((a["id"], a["cierre"], a["descripcion"], radar.ubicar(a)[1]), ("6", "2027-01-04", "Texto", "remoto_fuera"))

    def test_jobsoid_lee_lugar_y_fechas(self):
        d = [{"id": 1, "title": "Program Manager", "hostedUrl": "https://x/j/1", "type": "Full Time, Fully Remote", "description": "Texto",
              "postedDate": "2026-12-09T07:16:53.453", "closingDate": "2027-01-08T00:00:00", "location": {"title": "Bogotá", "country": "Colombia"}}]
        with mock.patch.object(P, "bajar_json", return_value=d):
            a, = P.jobsoid("x")
        self.assertEqual((a["publicado"], a["cierre"], a["remoto"], radar.ubicar(a)[0]), ("2026-12-09", "2027-01-08", True, ["Colombia"]))

    def test_gaia_usa_el_lugar_del_rss(self):
        x = """<rss xmlns:job_listing="https://www.no-burn.org"><channel><item><title>Officer</title><link>https://www.no-burn.org/job/officer/</link>
            <guid>https://www.no-burn.org/?post_type=job_listing&amp;p=150002</guid><pubDate>Thu, 10 Dec 2026 03:42:35 +0000</pubDate>
            <description>GAIA works in Latin America</description><job_listing:location>Philippines</job_listing:location></item></channel></rss>"""
        with mock.patch.object(S, "bajar", return_value=x):
            a, = S.gaia()
        self.assertEqual((a["id"], a["ubicacion"], radar.ubicar(a)[1]), ("150002", "Philippines", None))


if __name__ == "__main__":
    unittest.main()
