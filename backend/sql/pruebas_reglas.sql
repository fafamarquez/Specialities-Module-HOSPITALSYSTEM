-- Pruebas de reglas de negocio sobre el esquema (ejecutar sobre una BD recién creada)
-- Cada bloque DO espera que la operación falle; si no falla, lanza un error.
INSERT INTO usuario (correo, hash_contrasena, id_rol) VALUES
 ('ana.ruiz@complejo.mx', '$argon2id$v=19$m=65536,t=3,p=4$demo', 1),
 ('carlos.vega@complejo.mx', '$argon2id$v=19$m=65536,t=3,p=4$demo', 1),
 ('recepcion@complejo.mx', '$argon2id$v=19$m=65536,t=3,p=4$demo', 5);
INSERT INTO medico (id_usuario, cedula_profesional, nombres, primer_apellido, id_especialidad, id_jornada, institucion_egreso, domicilio, telefono, es_docente, fecha_contratacion)
VALUES (1, '1234567', 'Ana', 'Ruiz', 1, 1, 'UNAM', 'Av. Hospital 100', '5555555555', TRUE, '2020-01-01'),
       (2, '7654321', 'Carlos', 'Vega', 1, 1, 'IPN', 'Av. Hospital 100', '5555555556', FALSE, '2021-01-01');
INSERT INTO paciente (curp, nombres, primer_apellido, fecha_nacimiento, sexo, telefono)
VALUES ('PELJ720101HDFRPN09', 'Juan', 'Pérez', '1972-01-01', 'H', '5511111111');
INSERT INTO referencia (folio, id_paciente, id_especialidad, medico_general, motivo, fecha_emision)
VALUES ('REF-001', 1, 1, 'MG-01', 'Dolor torácico', CURRENT_DATE - 5),
       ('REF-OLD', 1, 1, 'MG-01', 'Control', CURRENT_DATE - 20);

-- 1) Cita de primera vez con referencia vigente: debe pasar
INSERT INTO cita (id_paciente, id_medico, inicio, id_estado_cita, registrada_por) VALUES (1, 1, (CURRENT_DATE + 1) + TIME '10:00', 1, 3);
INSERT INTO cita_primera_vez VALUES (1, 1);

-- 2) RN-01: referencia vencida debe fallar
INSERT INTO cita (id_paciente, id_medico, inicio, id_estado_cita, registrada_por) VALUES (1, 1, (CURRENT_DATE + 1) + TIME '11:00', 1, 3);
DO $$ BEGIN INSERT INTO cita_primera_vez VALUES (2, 2); RAISE EXCEPTION 'FALLO: aceptó referencia vencida';
EXCEPTION WHEN raise_exception THEN IF SQLERRM LIKE 'FALLO%' THEN RAISE; END IF; RAISE NOTICE 'OK RN-01 vencida: %', SQLERRM; END $$;

-- 3) RN-01: reutilizar referencia debe fallar
DO $$ BEGIN INSERT INTO cita_primera_vez VALUES (2, 1); RAISE EXCEPTION 'FALLO';
EXCEPTION WHEN unique_violation THEN RAISE NOTICE 'OK RN-01 uso único'; END $$;

-- 4) RN-15: mismo médico, mismo bloque activo debe fallar
DO $$ BEGIN INSERT INTO cita (id_paciente, id_medico, inicio, id_estado_cita, registrada_por) VALUES (1, 1, (CURRENT_DATE + 1) + TIME '10:00', 1, 3); RAISE EXCEPTION 'FALLO';
EXCEPTION WHEN unique_violation THEN RAISE NOTICE 'OK RN-15 traslape de cita'; END $$;

-- 5) RN-04: tarifa fuera de rango debe fallar
DO $$ BEGIN INSERT INTO tarifa_consulta (id_especialidad, monto, vigente_desde) VALUES (1, 2500, '2027-01-01'); RAISE EXCEPTION 'FALLO';
EXCEPTION WHEN check_violation THEN RAISE NOTICE 'OK RN-04 rango de tarifa'; END $$;

-- 6) RN-08: traslape en el mismo quirófano debe fallar
INSERT INTO solicitud_quirofano (id_paciente, id_medico, id_procedimiento, requiere_sangre, anestesiologo, num_enfermeros, fecha_preferida, justificacion, id_estado_cirugia)
VALUES (1, 1, 1, FALSE, 'AN-01', 2, CURRENT_DATE + 2, 'Apendicitis', 2), (1, 2, 2, FALSE, 'AN-02', 2, CURRENT_DATE + 2, 'Colelitiasis', 2);
INSERT INTO programacion_quirofano (id_solicitud, id_quirofano, inicio, fin) VALUES (1, 1, CURRENT_DATE + 2 + TIME '17:00', CURRENT_DATE + 2 + TIME '18:30');
DO $$ BEGIN INSERT INTO programacion_quirofano (id_solicitud, id_quirofano, inicio, fin) VALUES (2, 1, CURRENT_DATE + 2 + TIME '18:00', CURRENT_DATE + 2 + TIME '19:00'); RAISE EXCEPTION 'FALLO';
EXCEPTION WHEN exclusion_violation THEN RAISE NOTICE 'OK RN-08 traslape de quirófano'; END $$;
-- contiguo en el mismo quirófano: debe pasar
INSERT INTO programacion_quirofano (id_solicitud, id_quirofano, inicio, fin) VALUES (2, 1, CURRENT_DATE + 2 + TIME '18:30', CURRENT_DATE + 2 + TIME '19:00');

-- 7) RN-10: emergencia sin interconsulta debe fallar
DO $$ BEGIN INSERT INTO solicitud_quirofano (id_paciente, id_medico, id_procedimiento, es_emergencia, requiere_sangre, anestesiologo, num_enfermeros, fecha_preferida, justificacion, id_estado_cirugia)
VALUES (1, 1, 1, TRUE, FALSE, 'AN-01', 2, CURRENT_DATE, 'X', 1); RAISE EXCEPTION 'FALLO';
EXCEPTION WHEN check_violation THEN RAISE NOTICE 'OK RN-10 emergencia requiere interconsulta'; END $$;

-- 8) RN-11: doble firma; segunda firma del mismo rol debe fallar
INSERT INTO interconsulta (folio_urgencias, id_paciente, id_especialidad, id_medico, medico_urgencias, motivo, solicitada_en, id_estado_interconsulta)
VALUES ('URG-1', 1, 1, 1, 'MU-01', 'Dolor torácico', now(), 3);
INSERT INTO firma_alta (id_interconsulta, rol_firmante, firmante) VALUES (1, 'ESPECIALISTA', '1234567');
DO $$ BEGIN IF (SELECT alta_autorizada FROM v_alta_conjunta WHERE id_interconsulta = 1) THEN RAISE EXCEPTION 'FALLO: alta con una firma'; END IF;
RAISE NOTICE 'OK RN-11 una firma no autoriza el alta'; END $$;
DO $$ BEGIN INSERT INTO firma_alta (id_interconsulta, rol_firmante, firmante) VALUES (1, 'ESPECIALISTA', '1234567'); RAISE EXCEPTION 'FALLO';
EXCEPTION WHEN unique_violation THEN RAISE NOTICE 'OK RN-11 firma duplicada'; END $$;
INSERT INTO firma_alta (id_interconsulta, rol_firmante, firmante) VALUES (1, 'URGENCIAS', 'MU-01');
DO $$ BEGIN IF NOT (SELECT alta_autorizada FROM v_alta_conjunta WHERE id_interconsulta = 1) THEN RAISE EXCEPTION 'FALLO'; END IF;
RAISE NOTICE 'OK RN-11 dos firmas autorizan el alta'; END $$;

-- 9) RN-17: vinculación con médico no docente debe fallar
INSERT INTO usuario (correo, hash_contrasena, id_rol) VALUES ('res@complejo.mx', '$argon2id$demo', 3);
INSERT INTO residente (id_usuario, matricula, nombres, primer_apellido, grado, id_especialidad, fecha_ingreso) VALUES (4, 'R2026001', 'Luis', 'Hernández', 'R3', 1, '2024-03-01');
DO $$ BEGIN INSERT INTO vinculacion_academica (id_residente, id_docente, actividad, inicio) VALUES (1, 2, 'Consulta externa', CURRENT_DATE); RAISE EXCEPTION 'FALLO';
EXCEPTION WHEN raise_exception THEN IF SQLERRM LIKE 'FALLO%' THEN RAISE; END IF; RAISE NOTICE 'OK RN-17 docente obligatorio'; END $$;
INSERT INTO vinculacion_academica (id_residente, id_docente, actividad, inicio) VALUES (1, 1, 'Consulta externa', CURRENT_DATE);
DO $$ BEGIN INSERT INTO evaluacion (id_vinculacion, calificacion, comentarios) VALUES (1, 11, 'x'); RAISE EXCEPTION 'FALLO';
EXCEPTION WHEN check_violation THEN RAISE NOTICE 'OK RN-17 calificación 0–10'; END $$;

-- 10) RNF-4: consulta firmada no se modifica
INSERT INTO consulta (id_cita, motivo, nota_evolucion, firmada_en) VALUES (1, 'Dolor', 'Nota', now());
DO $$ BEGIN UPDATE consulta SET nota_evolucion = 'cambio', version = version + 1 WHERE id_consulta = 1; RAISE EXCEPTION 'FALLO';
EXCEPTION WHEN raise_exception THEN IF SQLERRM LIKE 'FALLO%' THEN RAISE; END IF; RAISE NOTICE 'OK RNF-4 consulta inmutable'; END $$;

-- 11) RN-13: honorarios por hospitalización
INSERT INTO orden_hospitalizacion (folio, id_paciente, id_medico, codigo_cie10, motivo, indicaciones, estado) VALUES ('HOS-1', 1, 1, 'I10', 'Crisis', 'Monitoreo', 'ACEPTADA');
INSERT INTO estancia (id_orden, ingreso, egreso) VALUES (1, '2026-12-01 08:00', '2026-12-08 08:00');
DO $$ DECLARE c INT; i NUMERIC; BEGIN SELECT ciclos, importe INTO c, i FROM v_honorarios_hospitalizacion WHERE id_estancia = 1;
IF c <> 2 OR i <> 2000 THEN RAISE EXCEPTION 'FALLO: % ciclos, %', c, i; END IF; RAISE NOTICE 'OK RN-13 7 días = 2 ciclos = $2,000'; END $$;
DO $$ BEGIN INSERT INTO orden_hospitalizacion (folio, id_paciente, id_medico, codigo_cie10, motivo, indicaciones, estado) VALUES ('HOS-2', 1, 1, 'I10', 'x', 'x', 'EMITIDA'); RAISE EXCEPTION 'FALLO';
EXCEPTION WHEN unique_violation THEN RAISE NOTICE 'OK ERR-29 orden activa duplicada'; END $$;
