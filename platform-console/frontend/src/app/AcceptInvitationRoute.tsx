import { useNavigate } from "react-router";

import { AcceptInvitationPage } from "@/pages/AcceptInvitationPage";

// Public: never touches the session (no refresh, no sign-in check).
export function AcceptInvitationRoute() {
  const navigate = useNavigate();
  return <AcceptInvitationPage onGoToLogin={() => navigate("/login")} />;
}
