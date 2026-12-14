/**
 * Plan-based visibility (UI only: the API refuses the same requests on its own).
 *
 * The server tells each signed-in user which features are NOT fully available (`featureAccess`,
 * only while the institution's enforcement is on). This maps screens to those features so the menus
 * and routes can hide what is unavailable. Students only ever receive this effect per feature, never
 * anything about the plan itself.
 */
export type FeatureLevel = "full" | "view_only" | "hidden";

// Longest prefix wins. Keep in step with backend/app/entitlements/catalog.py.
const FEATURE_BY_PATH: [string, string][] = [
  ["/app/institution/campuses", "core"],
  ["/app/institution/departments", "core"],
  ["/app/institution/profile", "core"],
  ["/app/institution/settings", "core"],
  ["/app/institution/email-settings", "email_settings"],
  ["/app/institution/programs", "academic_structure"],
  ["/app/institution/qualifications", "academic_structure"],
  ["/app/institution/academic-years", "academic_structure"],
  ["/app/institution/semesters", "academic_structure"],
  ["/app/institution/batches", "academic_structure"],
  ["/app/institution/sections", "academic_structure"],
  ["/app/institution/calendar", "academic_structure"],
  ["/app/people/users", "people_management"],
  ["/app/people/faculty", "people_management"],
  ["/app/people/trainers", "people_management"],
  ["/app/people/department-heads", "people_management"],
  ["/app/people/students", "people_management"],
  ["/app/people/enrollment", "people_management"],
  ["/app/people/placement-officers", "placement"],
  ["/app/people/import", "bulk_tools"],
  ["/app/lms", "lms_courses"],
  ["/student/learning", "lms_courses"],
  ["/student/assignments", "lms_courses"],
];

export function featureForPath(path: string): string | null {
  let best: string | null = null;
  let bestLength = -1;
  for (const [prefix, feature] of FEATURE_BY_PATH) {
    if ((path === prefix || path.startsWith(`${prefix}/`)) && prefix.length > bestLength) {
      best = feature;
      bestLength = prefix.length;
    }
  }
  return best;
}

export function levelForPath(
  featureAccess: Record<string, string> | undefined,
  path: string,
): FeatureLevel {
  const feature = featureForPath(path);
  const level = feature ? featureAccess?.[feature] : undefined;
  return level === "hidden" || level === "view_only" ? level : "full";
}
