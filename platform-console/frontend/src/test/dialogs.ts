import { waitFor, within } from "@testing-library/react";
import type { UserEvent } from "@testing-library/user-event";
import { expect } from "vitest";

// Choose a role in a dialog's "Role" dropdown. The dropdown is disabled while the role list loads
// (and selecting in a disabled control does nothing), so wait until it is usable and offers the
// role before choosing.
export async function chooseRole(person: UserEvent, dialog: HTMLElement, roleId: string) {
  const select = (await within(dialog).findByLabelText("Role")) as HTMLSelectElement;
  await waitFor(() => {
    expect(select.disabled).toBe(false);
    expect(select.querySelector(`option[value="${roleId}"]`)).not.toBeNull();
  });
  await person.selectOptions(select, roleId);
}
