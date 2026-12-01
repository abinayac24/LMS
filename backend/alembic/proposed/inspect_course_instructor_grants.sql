-- READ-ONLY inspection for the proposed 0011b migration (it only SELECTs and RAISEs NOTICEs).
--
--   docker compose exec -T postgres psql -U lms_owner -d lms < backend/alembic/proposed/inspect_course_instructor_grants.sql
--
-- The tenant tables have FORCED row-level security, so each institution is bound in turn
-- (set_config is transaction-local and is discarded when the block ends). Nothing is written.
--
-- Per institution it reports:
--   candidates : faculty@course grants WITH a course_instructors row  -> the migration would convert these
--   left_alone : faculty@course grants WITHOUT one (made manually)    -> never touched
--   orphan_ci  : course_instructors rows with no course grant at all   -> ignored (already inconsistent)
--   not_active : instructors that are not active staff                 -> the new endpoint would refuse them
DO $$
DECLARE
  t record;
  candidates int; left_alone int; orphan_ci int; not_active int;
BEGIN
  FOR t IN SELECT id, slug FROM tenants ORDER BY slug LOOP
    PERFORM set_config('app.tenant_id', t.id::text, true);

    SELECT count(*) INTO candidates
    FROM user_roles ur JOIN roles r ON r.id = ur.role_id AND r.key = 'faculty'
    WHERE ur.scope_type = 'course'
      AND EXISTS (SELECT 1 FROM course_instructors ci
                  WHERE ci.user_id = ur.user_id AND ci.course_id = ur.scope_id);

    SELECT count(*) INTO left_alone
    FROM user_roles ur JOIN roles r ON r.id = ur.role_id AND r.key = 'faculty'
    WHERE ur.scope_type = 'course'
      AND NOT EXISTS (SELECT 1 FROM course_instructors ci
                      WHERE ci.user_id = ur.user_id AND ci.course_id = ur.scope_id);

    SELECT count(*) INTO orphan_ci
    FROM course_instructors ci
    WHERE NOT EXISTS (SELECT 1 FROM user_roles ur
                      WHERE ur.user_id = ci.user_id AND ur.scope_type = 'course' AND ur.scope_id = ci.course_id);

    SELECT count(*) INTO not_active
    FROM course_instructors ci
    JOIN users u ON u.id = ci.user_id
    JOIN tenant_memberships m ON m.user_id = ci.user_id
    WHERE m.user_type <> 'staff' OR m.status <> 'active' OR u.status <> 'active';

    IF candidates + left_alone + orphan_ci + not_active > 0 THEN
      RAISE NOTICE 'tenant % : candidates=% left_alone=% orphan_ci=% not_active=%',
        t.slug, candidates, left_alone, orphan_ci, not_active;
    END IF;
  END LOOP;
  RAISE NOTICE 'inspection finished (institutions not listed have nothing to convert)';
END
$$;
