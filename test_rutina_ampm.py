"""Regresiones del proxy de rutinas AM/PM sin red ni datos reales."""
import http.client
import json
from pathlib import Path
import socketserver
import threading
import unittest
from unittest.mock import call
from unittest.mock import patch

import rutina_server


class ThreadingHTTPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True


class RutinaAmPmTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(('127.0.0.1', 0), rutina_server.Handler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def request(self, method, path, body=None):
        conn = http.client.HTTPConnection('127.0.0.1', self.port, timeout=3)
        headers = {}
        if body is not None:
            headers['Content-Type'] = 'application/x-www-form-urlencoded'
            headers['X-Requested-With'] = 'XMLHttpRequest'
        conn.request(method, path, body=body, headers=headers)
        response = conn.getresponse()
        result = response.status, response.read().decode('utf-8'), dict(response.getheaders())
        conn.close()
        return result

    def test_horarios_regulares_exactos_no_incluyen_fin_de_semana(self):
        self.assertEqual(rutina_server.jornadas_regulares('2026-10-26'), ('PM',))
        self.assertEqual(rutina_server.jornadas_regulares('2026-10-27'), ('AM', 'PM'))
        self.assertEqual(rutina_server.jornadas_regulares('2026-10-28'), ('PM',))
        self.assertEqual(rutina_server.jornadas_regulares('2026-10-29'), ('AM', 'PM'))
        self.assertEqual(rutina_server.jornadas_regulares('2026-10-30'), ('PM',))
        self.assertEqual(rutina_server.jornadas_regulares('2026-10-31'), ())
        self.assertEqual(rutina_server.jornadas_regulares('2026-11-01'), ())

    @patch.object(rutina_server, 'leer_rutina_datos', return_value={
        'fecha': '2026-10-26', 'jornada': 'AM', 'contenido': '', 'encontrada': False
    })
    def test_selector_secundario_rechaza_am_regular_en_lunes(self, read):
        status, _body, _headers = self.request('GET', '/rutina?fecha=2026-10-26&jornada=AM')
        self.assertEqual(status, 400)
        read.assert_called_once_with('2026-10-26', 'AM')

    @patch.object(rutina_server, 'leer_rutina_datos')
    def test_selector_secundario_preserva_am_guardada_como_excepcion(self, read):
        def routine(fecha, jornada):
            found = jornada == 'AM'
            return {'fecha': fecha, 'jornada': jornada,
                    'contenido': 'RUTINA AM EXCEPCIONAL' if found else '', 'encontrada': found}
        read.side_effect = routine
        status, body, _headers = self.request('GET', '/rutina?fecha=2026-10-26&jornada=AM')
        self.assertEqual(status, 200)
        self.assertIn('<option value="AM" selected>AM · excepción guardada</option>', body)
        self.assertIn('<option value="PM">PM</option>', body)
        self.assertIn('RUTINA AM EXCEPCIONAL', body)

    @patch.object(rutina_server, 'leer_rutina_datos', return_value={
        'fecha': '2026-10-31', 'jornada': 'legacy', 'contenido': 'RUTINA HISTORICA', 'encontrada': True
    })
    def test_selector_historico_es_solo_lectura_y_no_habilita_guardado(self, _read):
        status, body, _headers = self.request('GET', '/rutina?fecha=2026-10-31&jornada=legacy')
        self.assertEqual(status, 200)
        self.assertIn('Rutina histórica sin jornada · solo lectura', body)
        self.assertIn('name="jornada" value="legacy"', body)
        self.assertIn('textarea name="rutina" readonly', body)
        self.assertIn('<button type="submit" disabled>', body)

    @patch.object(rutina_server, 'panel_request')
    def test_get_jornada_seleccionada_se_delega_y_expone_si_existe(self, panel):
        panel.return_value = (200, json.dumps({
            'fecha': '2026-10-29', 'jornada': 'PM', 'contenido': 'RUTINA PM', 'encontrada': True
        }))

        status, body, headers = self.request('GET', '/api/rutina?fecha=2026-10-29&jornada=PM')

        self.assertEqual(status, 200)
        self.assertEqual(body, 'RUTINA PM')
        self.assertEqual(headers.get('X-Rutina-Encontrada'), '1')
        panel.assert_called_once_with('GET', '/api/rutina', params={
            'fecha': '2026-10-29', 'jornada': 'PM'
        })

    @patch.object(rutina_server, 'panel_request')
    def test_get_legacy_sin_jornada_no_se_presenta_como_am_o_pm(self, panel):
        panel.return_value = (200, json.dumps({
            'fecha': '2026-10-29', 'jornada': 'legacy', 'contenido': 'RUTINA LEGACY', 'encontrada': True
        }))

        status, body, headers = self.request('GET', '/api/rutina?fecha=2026-10-29&jornada=legacy')

        self.assertEqual(status, 200)
        self.assertEqual(body, 'RUTINA LEGACY')
        self.assertEqual(headers.get('X-Rutina-Encontrada'), '1')
        panel.assert_called_once_with('GET', '/api/rutina', params={
            'fecha': '2026-10-29', 'jornada': 'legacy'
        })

    @patch.object(rutina_server, 'panel_request')
    def test_get_no_clasifica_como_am_si_panel_ignora_el_parametro(self, panel):
        panel.return_value = (200, json.dumps({
            'fecha': '2026-10-29', 'contenido': 'rutina legacy de API antigua'
        }))

        status, _body, _headers = self.request('GET', '/api/rutina?fecha=2026-10-29&jornada=AM')

        self.assertEqual(status, 502)
        panel.assert_called_once_with('GET', '/api/rutina', params={
            'fecha': '2026-10-29', 'jornada': 'AM'
        })

    @patch.object(rutina_server, 'panel_request')
    def test_historial_vacio_no_devuelve_plantilla_como_si_existiera(self, panel):
        panel.return_value = (200, json.dumps({
            'fecha': '2026-10-29', 'jornada': 'legacy',
            'contenido': 'PREPARACION\n\nCALENTAMIENTO', 'encontrada': False,
        }))

        status, body, headers = self.request('GET', '/api/rutina?fecha=2026-10-29&jornada=legacy')

        self.assertEqual(status, 200)
        self.assertEqual(body, '')
        self.assertEqual(headers.get('X-Rutina-Encontrada'), '0')

    @patch.object(rutina_server, 'panel_request')
    def test_post_am_pm_persiste_la_jornada_explicita(self, panel):
        panel.side_effect = [
            (200, json.dumps({
                'fecha': '2026-10-29', 'jornada': 'PM', 'contenido': '', 'encontrada': False
            })),
            (200, '{"ok":true,"jornada":"PM"}'),
        ]

        status, body, _headers = self.request(
            'POST', '/guardar', 'fecha=2026-10-29&jornada=PM&rutina=RUTINA+PM'
        )

        self.assertEqual((status, body), (200, 'ok'))
        self.assertEqual(panel.call_args_list, [
            call('GET', '/api/rutina', params={'fecha': '2026-10-29', 'jornada': 'PM'}),
            call('POST', '/api/rutina', json_body={
                'fecha': '2026-10-29', 'contenido': 'RUTINA PM', 'jornada': 'PM'
            }),
        ])

    @patch.object(rutina_server, 'panel_request')
    def test_no_guarda_en_api_antigua_que_no_confirma_jornada(self, panel):
        panel.return_value = (200, json.dumps({'fecha': '2026-10-29', 'contenido': 'rutina histórica'}))

        status, _body, _headers = self.request(
            'POST', '/guardar', 'fecha=2026-10-29&jornada=AM&rutina=NO+CLASIFICAR'
        )

        self.assertEqual(status, 502)
        panel.assert_called_once_with('GET', '/api/rutina', params={
            'fecha': '2026-10-29', 'jornada': 'AM'
        })

    @patch.object(rutina_server, 'panel_request')
    def test_cliente_antiguo_sin_jornada_conserva_payload_legacy(self, panel):
        panel.return_value = (200, '{"ok":true}')

        status, body, _headers = self.request(
            'POST', '/guardar', 'fecha=2026-10-29&rutina=RUTINA+HISTORICA'
        )

        self.assertEqual((status, body), (200, 'ok'))
        panel.assert_called_once_with('POST', '/api/rutina', json_body={
            'fecha': '2026-10-29', 'contenido': 'RUTINA HISTORICA'
        })

    @patch.object(rutina_server, 'panel_request')
    def test_no_permite_guardar_historial_legacy_como_si_fuera_jornada(self, panel):
        status, _body, _headers = self.request(
            'POST', '/guardar', 'fecha=2026-10-29&jornada=legacy&rutina=RUTINA'
        )

        self.assertEqual(status, 400)
        panel.assert_not_called()

    @patch.object(rutina_server, 'dias_rutinas_guardadas', return_value=['2026-10-31', '2026-10-29'])
    @patch.object(rutina_server, 'dias_disponibles', return_value=['2026-10-31', '2026-10-30'])
    @patch.object(rutina_server, 'maniana', return_value='2026-10-31')
    @patch.object(rutina_server, 'hoy', return_value='2026-10-30')
    def test_dias_incluye_lista_aditiva_de_rutinas_guardadas(self, _hoy, _maniana, _dias, _guardados):
        status, body, _headers = self.request('GET', '/api/rutina/dias')
        self.assertEqual(status, 200)
        self.assertIn('HOY:2026-10-30\n', body)
        self.assertIn('MANIANA:2026-10-31\n', body)
        self.assertIn('DIAS:2026-10-31,2026-10-30\n', body)
        self.assertIn('GUARDADOS:2026-10-31,2026-10-29', body)

    def test_ui_simplifica_jornadas_y_recupera_legacy_desde_calendario(self):
        source = Path(rutina_server.DIRECTORY, 'index.html').read_text(encoding='utf-8')
        self.assertIn('id="rutinaJornadaAM"', source)
        self.assertIn('id="rutinaJornadaPM"', source)
        self.assertNotIn('id="rutinaJornadaLegacy"', source)
        self.assertNotIn('>HISTORIAL</div>', source)
        self.assertIn('>AM</div>', source)
        self.assertIn('>PM</div>', source)
        self.assertRegex(source, r'<div id="rutinaJornadaAM"[^>]*>AM</div>')
        self.assertRegex(source, r'<div id="rutinaJornadaPM"[^>]*>PM</div>')
        self.assertNotIn('MAR / JUE · 07:00', source)
        self.assertNotIn('LUN–VIE · 19:30', source)
        self.assertIn('id="rutinaWeekNav"', source)
        self.assertIn('id="rutinaCalendarGrid"', source)
        self.assertIn("function pintarCalendario()", source)
        self.assertIn("diasGuardadosCache = guardados === null", source)
        self.assertIn('rutinaWeekDays', source)
        self.assertIn('rutinaCalendarOpen', source)
        self.assertIn('var HORARIOS_HABITUALES = {', source)
        self.assertIn("1: [{ jornada: 'PM', hora: '19:30' }]", source)
        self.assertIn("2: [{ jornada: 'AM', hora: '07:00' }, { jornada: 'PM', hora: '19:30' }]", source)
        self.assertIn("3: [{ jornada: 'PM', hora: '19:30' }]", source)
        self.assertIn("4: [{ jornada: 'AM', hora: '07:00' }, { jornada: 'PM', hora: '19:30' }]", source)
        self.assertIn("5: [{ jornada: 'PM', hora: '19:30' }]", source)
        self.assertIn('function jornadaRegularPorDia(dia, jornada)', source)
        self.assertIn('function rutinaDiaRegular(fecha)', source)
        self.assertIn('function siguienteFechaRegular(fecha)', source)
        self.assertIn("if (!slots.length) { return 'PM'; }", source)
        self.assertIn('no es una clase regular', source)
        self.assertIn('rutinaWeekDay.exception', source)
        self.assertIn('calendarDay.exception', source)
        self.assertIn("'&jornada=' + encodeURIComponent(jornadaSeleccionada)", source)
        self.assertIn("'&jornada=legacy'", source)
        self.assertIn('function cargarRutinaAntigua(fecha)', source)
        self.assertIn('rutinaText.readOnly = rutinaViendoLegacy', source)
        self.assertIn('USAR COMO BASE · AM', source)
        self.assertIn('USAR COMO BASE · PM', source)
        self.assertNotIn('EDITAR COPIA AM', source)
        self.assertNotIn('EDITAR COPIA PM', source)
        self.assertIn('rutina histórica como base', source)


if __name__ == '__main__':
    unittest.main()
