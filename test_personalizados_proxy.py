"""Contratos de solo servidor para el puente autenticado de rutinas personales."""
import http.client
import json
from pathlib import Path
import socketserver
import threading
import unittest
from unittest.mock import patch

import rutina_server


class ThreadingHTTPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True


class PersonalizadosProxyTest(unittest.TestCase):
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

    def request(self, method, path, body=None, authenticated=False):
        connection = http.client.HTTPConnection('127.0.0.1', self.port, timeout=3)
        headers = {}
        if authenticated:
            headers['Cookie'] = '{}={}'.format(rutina_server.OFICINA_COOKIE, rutina_server.crear_token_oficina())
        if body is not None:
            headers['Content-Type'] = 'application/json'
        connection.request(method, path, body=body, headers=headers)
        response = connection.getresponse()
        result = response.status, response.read().decode('utf-8'), dict(response.getheaders())
        connection.close()
        return result

    def test_acceso_personalizado_reabre_login_y_refresca_padron(self):
        html = (Path(rutina_server.DIRECTORY) / 'index.html').read_text(encoding='utf-8')
        self.assertIn('>Personalizado</div>', html)
        self.assertIn('+ Agregar alumno personalizado', html)
        self.assertIn("action: 'inicializar_alumnos_personalizados'", html)
        self.assertIn("action: 'agregar_alumno_personalizado'", html)
        self.assertIn('personalStudents.length; i++', html)
        self.assertNotIn('personalStudents.slice(0, 4)', html)
        self.assertIn('personalIdentitySummary', html)
        self.assertIn('VÍNCULO CONFIRMADO', html)
        self.assertIn('PERFIL PENDIENTE', html)
        self.assertIn('requiere identificación manual', html)
        self.assertIn('personalMembresiaBanner', html)
        self.assertIn('personalStudentMembresia', html)
        self.assertIn('personalMembresiaBloqueada', html)
        identity_check = html.index('!data.ok || data.vinculado !== true')
        save_ready = html.index('personalText.disabled = false;', identity_check)
        self.assertLess(identity_check, save_ready)
        self.assertIn("personalLoginBtn.addEventListener('click', function () { mostrarLogin(); }", html)
        self.assertIn("if (typeof cargarPersonalizados === 'function') { cargarPersonalizados(); }", html)
        self.assertIn("personalText.addEventListener('input', updatePersonalSaveState", html)

    def test_script_index_es_es5_puro_para_ipad1(self):
        html = (Path(rutina_server.DIRECTORY) / 'index.html').read_text(encoding='utf-8')
        script = html.split('<script type="text/javascript">', 1)[1].rsplit('</script>', 1)[0]
        self.assertNotRegex(script, r'(?m)^\s*(const|let)\s+')
        self.assertNotIn('=>', script)
        self.assertNotIn('`', script)

    @patch.object(rutina_server, 'panel_request')
    def test_get_de_alumnos_requiere_sesion_y_usa_proxy_secreto(self, panel):
        panel.return_value = (200, '{"ok":true,"alumnos":[{"id":7001,"nombre":"Fixture"}]}')
        status, _body, _headers = self.request('GET', '/api/personalizados?action=alumnos')
        self.assertEqual(status, 401)
        panel.assert_not_called()

        status, body, headers = self.request('GET', '/api/personalizados?action=alumnos', authenticated=True)
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)['alumnos'][0]['id'], 7001)
        self.assertEqual(headers.get('Cache-Control'), 'no-store, max-age=0')
        panel.assert_called_once_with('GET', '/api/ipad/entrenamiento', params={'action': 'alumnos'})

    @patch.object(rutina_server, 'panel_request')
    def test_proxy_busqueda_personalizados_valida_termino_y_reenvia_sin_cargar_padron(self, panel):
        panel.return_value = (200, '{"ok":true,"alumnos":[]}')
        status, _body, _headers = self.request(
            'GET', '/api/personalizados?action=buscar_personalizados&q=m', authenticated=True
        )
        self.assertEqual(status, 400)
        panel.assert_not_called()

        status, body, _headers = self.request(
            'GET', '/api/personalizados?action=buscar_personalizados&q=Marcelo', authenticated=True
        )
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(body)['ok'])
        panel.assert_called_once_with('GET', '/api/ipad/entrenamiento', params={
            'action': 'buscar_personalizados', 'q': 'Marcelo'
        })

    @patch.object(rutina_server, 'panel_request')
    def test_post_solo_reenvia_acciones_permitidas_y_no_filtra_error_remoto(self, panel):
        payload = {'action': 'registrar_serie', 'alumnoId': 7001, 'sesionId': 'synthetic-session'}
        panel.return_value = (200, '{"ok":true,"sesion":{"id":"synthetic-session"}}')
        status, body, _headers = self.request('POST', '/api/personalizados', json.dumps(payload), authenticated=True)
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(body)['ok'])
        panel.assert_called_once_with('POST', '/api/ipad/entrenamiento', json_body=payload)

        panel.reset_mock()
        bad = {'action': 'arbitrary_admin_action', 'secret': 'must-not-forward'}
        status, _body, _headers = self.request('POST', '/api/personalizados', json.dumps(bad), authenticated=True)
        self.assertEqual(status, 400)
        panel.assert_not_called()

    @patch.object(rutina_server, 'panel_request')
    def test_seleccion_de_alumno_prepara_identidad_por_proxy_autenticado(self, panel):
        payload = {'action': 'preparar_alumno', 'alumnoId': 73001}
        panel.return_value = (201, '{"ok":true,"alumnoId":73001,"vinculado":true,"creado":true}')
        status, body, _headers = self.request('POST', '/api/personalizados', json.dumps(payload), authenticated=True)
        self.assertEqual(status, 201)
        self.assertTrue(json.loads(body)['creado'])
        panel.assert_called_once_with('POST', '/api/ipad/entrenamiento', json_body=payload)

    @patch.object(rutina_server, 'panel_request')
    def test_sesion_libre_se_reenvia_sin_transformar_y_requiere_oficina(self, panel):
        payload = {
            'action': 'guardar_sesion_texto_libre',
            'alumnoId': 73001,
            'sessionId': 'ps_fixture_session_0001',
            'contenidoLibre': 'Trabajo sintético de fuerza y movilidad.',
            'fecha': '2026-10-31',
            'jornada': 'AM',
        }
        panel.return_value = (200, json.dumps({'ok': True, 'sesion': {'id': payload['sessionId']}}))

        status, body, _headers = self.request('POST', '/api/personalizados', json.dumps(payload))
        self.assertEqual(status, 401)
        panel.assert_not_called()

        status, body, _headers = self.request('POST', '/api/personalizados', json.dumps(payload), authenticated=True)
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)['sesion']['id'], payload['sessionId'])
        panel.assert_called_once_with('POST', '/api/ipad/entrenamiento', json_body=payload)

    @patch.object(rutina_server, 'panel_request')
    def test_post_sin_sesion_no_escribe_y_errores_remotos_salen_redactados(self, panel):
        payload = {'action': 'crear_y_iniciar', 'alumnoId': 7001, 'titulo': 'Fixture'}
        status, _body, _headers = self.request('POST', '/api/personalizados', json.dumps(payload))
        self.assertEqual(status, 401)
        panel.assert_not_called()

        panel.side_effect = rutina_server.PanelError(409, '{"error":"mensaje privado que no se debe devolver"}')
        status, body, _headers = self.request('POST', '/api/personalizados', json.dumps(payload), authenticated=True)
        self.assertEqual(status, 409)
        self.assertNotIn('mensaje privado', body)
        self.assertEqual(json.loads(body)['error'], 'El alumno ya tiene una sesión abierta o hay un conflicto de edición.')

    @patch.object(rutina_server, 'panel_request')
    def test_403_bloqueo_membresia_expone_metadata_segura_sin_filtrar_raw_error(self, panel):
        payload = {'action': 'guardar_sesion_texto_libre', 'alumnoId': 7001, 'sessionId': 'ps_x', 'contenidoLibre': 'Rutina'}
        panel.side_effect = rutina_server.PanelError(
            403,
            json.dumps({
                'ok': False,
                'error': 'detalle privado interno SQL',
                'bloqueadoPorMembresia': True,
                'membresia': {'estado': 'vencido', 'etiqueta': 'Vencido', 'accesoEntrenamiento': False},
            }),
        )
        status, body, _headers = self.request('POST', '/api/personalizados', json.dumps(payload), authenticated=True)
        self.assertEqual(status, 403)
        self.assertNotIn('detalle privado interno', body)
        data = json.loads(body)
        self.assertTrue(data['bloqueadoPorMembresia'])
        self.assertEqual(data['membresia']['estado'], 'vencido')
        self.assertIn('Vencido', data['error'])

    @patch.object(rutina_server, 'panel_request')
    def test_proxy_solo_permite_inicializar_y_agregar_seleccion_personalizada_con_oficina(self, panel):
        payload = {'action': 'inicializar_alumnos_personalizados'}
        status, _body, _headers = self.request('POST', '/api/personalizados', json.dumps(payload))
        self.assertEqual(status, 401)
        panel.assert_not_called()

        panel.return_value = (200, '{"ok":true,"alumnos":[]}')
        status, body, _headers = self.request(
            'POST', '/api/personalizados', json.dumps(payload), authenticated=True
        )
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(body)['ok'])
        panel.assert_called_once_with('POST', '/api/ipad/entrenamiento', json_body=payload)

        panel.reset_mock()
        payload = {'action': 'agregar_alumno_personalizado', 'alumnoId': 73001}
        panel.return_value = (201, '{"ok":true,"agregado":true}')
        status, body, _headers = self.request(
            'POST', '/api/personalizados', json.dumps(payload), authenticated=True
        )
        self.assertEqual(status, 201)
        self.assertTrue(json.loads(body)['agregado'])
        panel.assert_called_once_with('POST', '/api/ipad/entrenamiento', json_body=payload)

        panel.reset_mock()
        bad = {'action': 'unlisted_selection_change', 'alumnoId': 73001}
        status, _body, _headers = self.request(
            'POST', '/api/personalizados', json.dumps(bad), authenticated=True
        )
        self.assertEqual(status, 400)
        panel.assert_not_called()

    @patch.object(rutina_server, 'panel_request')
    def test_get_historial_valida_identificador_antes_de_consultar_panel(self, panel):
        status, _body, _headers = self.request(
            'GET', '/api/personalizados?action=historial&alumnoId=../otro', authenticated=True
        )
        self.assertEqual(status, 400)
        panel.assert_not_called()


if __name__ == '__main__':
    unittest.main()
