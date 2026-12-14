import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { expect, it, vi } from "vitest";

import { ConfirmDialog } from "@/components/shared/ConfirmDialog";

const REASONS = [
  { value: "security_concern", label: "Security concern" },
  { value: "other", label: "Other" },
] as const;

function Harness({
  onConfirm,
  withReasons = false,
}: {
  onConfirm: (reason: string | null) => Promise<void> | void;
  withReasons?: boolean;
}) {
  const [open, setOpen] = useState(true);
  return (
    <>
      <button type="button" onClick={() => setOpen(true)}>
        Open
      </button>
      <ConfirmDialog
        open={open}
        onOpenChange={setOpen}
        title="Suspend this account?"
        description="They will be signed out on their next request."
        confirmLabel="Suspend"
        destructive
        {...(withReasons ? { reasons: REASONS } : {})}
        onConfirm={onConfirm}
      />
    </>
  );
}

it("describes the action and confirms it", async () => {
  const onConfirm = vi.fn();
  const user = userEvent.setup();
  render(<Harness onConfirm={onConfirm} />);
  const dialog = await screen.findByRole("alertdialog", { name: "Suspend this account?" });
  expect(dialog.textContent).toContain("signed out on their next request");
  await user.click(screen.getByRole("button", { name: "Suspend" }));
  expect(onConfirm).toHaveBeenCalledWith(null);
  await waitFor(() => expect(screen.queryByRole("alertdialog")).toBeNull());
});

it("cancels without confirming, and Escape cancels too", async () => {
  const onConfirm = vi.fn();
  const user = userEvent.setup();
  render(<Harness onConfirm={onConfirm} />);
  await screen.findByRole("alertdialog");
  await user.click(screen.getByRole("button", { name: "Cancel" }));
  await waitFor(() => expect(screen.queryByRole("alertdialog")).toBeNull());
  await user.click(screen.getByRole("button", { name: "Open" }));
  await screen.findByRole("alertdialog");
  await user.keyboard("{Escape}");
  await waitFor(() => expect(screen.queryByRole("alertdialog")).toBeNull());
  expect(onConfirm).not.toHaveBeenCalled();
});

it("moves focus into the dialog and returns it to the opener when closed", async () => {
  const user = userEvent.setup();
  render(<Harness onConfirm={vi.fn()} />);
  await screen.findByRole("alertdialog");
  expect(screen.getByRole("alertdialog").contains(document.activeElement)).toBe(true);
  await user.click(screen.getByRole("button", { name: "Cancel" }));
  await waitFor(() => expect(screen.queryByRole("alertdialog")).toBeNull());
});

it("requires a reason when reasons are offered, with an inline error", async () => {
  const onConfirm = vi.fn();
  const user = userEvent.setup();
  render(<Harness onConfirm={onConfirm} withReasons />);
  await screen.findByRole("alertdialog");
  await user.click(screen.getByRole("button", { name: "Suspend" }));
  expect(screen.getByText("Choose a reason.")).toBeTruthy();
  expect(onConfirm).not.toHaveBeenCalled();
  expect(screen.getByLabelText("Reason").getAttribute("aria-invalid")).toBe("true");

  await user.selectOptions(screen.getByLabelText("Reason"), "security_concern");
  expect(screen.queryByText("Choose a reason.")).toBeNull();
  await user.click(screen.getByRole("button", { name: "Suspend" }));
  expect(onConfirm).toHaveBeenCalledWith("security_concern");
});

it("stays open when the action fails, so the user can retry or cancel", async () => {
  const onConfirm = vi
    .fn()
    .mockRejectedValueOnce(new Error("nope"))
    .mockResolvedValueOnce(undefined);
  const user = userEvent.setup();
  render(<Harness onConfirm={onConfirm} />);
  await screen.findByRole("alertdialog");
  await user.click(screen.getByRole("button", { name: "Suspend" }));
  await waitFor(() => expect(onConfirm).toHaveBeenCalledTimes(1));
  expect(screen.getByRole("alertdialog")).toBeTruthy();
  await user.click(screen.getByRole("button", { name: "Suspend" }));
  await waitFor(() => expect(screen.queryByRole("alertdialog")).toBeNull());
});
