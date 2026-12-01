import { useEffect, useState, type FormEvent } from "react";
import { ArrowLeft, CheckCircle2, KeyRound, Loader2, RefreshCw } from "lucide-react";

import { ApiError } from "@/api/client";
import { requestPasswordResetOtp, verifyOtpAndResetPassword } from "@/api/auth";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { PasswordInput } from "@/components/ui/PasswordInput";

interface ForgotPasswordModalProps {
  open: boolean;
  onClose: () => void;
  defaultEmail?: string;
}

export function ForgotPasswordModal({
  open,
  onClose,
  defaultEmail = "",
}: ForgotPasswordModalProps) {
  const [step, setStep] = useState<"request" | "verify" | "success">("request");
  const [email, setEmail] = useState(defaultEmail);
  const [otp, setOtp] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [cooldown, setCooldown] = useState(0);

  useEffect(() => {
    if (open) {
      setEmail(defaultEmail);
      setStep("request");
      setError(null);
      setOtp("");
      setNewPassword("");
      setConfirmPassword("");
    }
  }, [open, defaultEmail]);

  // 30-sec cooldown countdown timer
  useEffect(() => {
    if (cooldown <= 0) return;
    const timer = setInterval(() => {
      setCooldown((prev) => Math.max(0, prev - 1));
    }, 1000);
    return () => clearInterval(timer);
  }, [cooldown]);

  if (!open) return null;

  const handleRequestOtp = async (e: FormEvent) => {
    e.preventDefault();
    if (!email.trim()) {
      setError("Please enter your registered email address.");
      return;
    }
    setError(null);
    setLoading(true);
    try {
      const res = await requestPasswordResetOtp(email.trim());
      setCooldown(res.cooldown_seconds || 30);
      setStep("verify");
    } catch (err) {
      if (err instanceof ApiError) {
        if (err.status === 404) {
          setError("User email not found.");
        } else if (err.status === 429) {
          setError("Please wait for the cooldown before requesting another code.");
        } else {
          setError(err.message || "Failed to send verification code.");
        }
      } else {
        setError("Failed to send verification code. Please check connection.");
      }
    } finally {
      setLoading(false);
    }
  };

  const handleVerifyAndReset = async (e: FormEvent) => {
    e.preventDefault();
    if (!otp.trim() || otp.trim().length !== 6) {
      setError("Please enter the 6-digit verification code.");
      return;
    }
    if (newPassword.length < 8) {
      setError("Password must be at least 8 characters long.");
      return;
    }
    if (newPassword !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    setError(null);
    setLoading(true);
    try {
      await verifyOtpAndResetPassword({
        email: email.trim(),
        otp: otp.trim(),
        new_password: newPassword,
      });
      setStep("success");
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message || "Failed to reset password.");
      } else {
        setError("Failed to reset password. Please check your connection.");
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-xs p-4">
      <div className="w-full max-w-md rounded-xl border border-border bg-card p-6 shadow-xl animate-in fade-in-0 zoom-in-95">
        {step === "request" && (
          <form onSubmit={handleRequestOtp} className="space-y-4">
            <div className="flex items-center gap-2">
              <div className="p-2 rounded-lg bg-primary/10 text-primary">
                <KeyRound className="size-5" />
              </div>
              <div>
                <h3 className="text-lg font-semibold text-foreground">Forgot Password</h3>
                <p className="text-xs text-muted-foreground">
                  Enter your registered email to receive a verification code.
                </p>
              </div>
            </div>

            {error ? (
              <Alert variant="danger" role="alert">
                {error}
              </Alert>
            ) : null}

            <div>
              <Label htmlFor="reset-email">Email Address</Label>
              <Input
                id="reset-email"
                type="email"
                autoFocus
                placeholder="name@organization.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                disabled={loading}
              />
            </div>

            <div className="flex items-center justify-between pt-2">
              <Button type="button" variant="ghost" size="sm" onClick={onClose} disabled={loading}>
                <ArrowLeft className="size-4 mr-1" /> Back to sign in
              </Button>
              <Button type="submit" disabled={loading}>
                {loading ? (
                  <>
                    <Loader2 className="size-4 mr-2 animate-spin" /> Sending…
                  </>
                ) : (
                  "Send Code"
                )}
              </Button>
            </div>
          </form>
        )}

        {step === "verify" && (
          <form onSubmit={handleVerifyAndReset} className="space-y-4">
            <div className="flex items-center gap-2">
              <div className="p-2 rounded-lg bg-primary/10 text-primary">
                <KeyRound className="size-5" />
              </div>
              <div>
                <h3 className="text-lg font-semibold text-foreground">Reset Password</h3>
                <p className="text-xs text-muted-foreground">
                  Code sent to{" "}
                  <span className="font-mono text-foreground font-medium">{email}</span>
                </p>
              </div>
            </div>

            {error ? (
              <Alert variant="danger" role="alert">
                {error}
              </Alert>
            ) : null}

            <div>
              <Label htmlFor="reset-otp">6-Digit Verification Code</Label>
              <Input
                id="reset-otp"
                type="text"
                autoFocus
                maxLength={6}
                placeholder="123456"
                className="text-center font-mono tracking-widest text-lg font-bold"
                value={otp}
                onChange={(e) => setOtp(e.target.value.replace(/\D/g, ""))}
                disabled={loading}
              />
            </div>

            <div>
              <Label htmlFor="reset-new-password">New Password</Label>
              <PasswordInput
                id="reset-new-password"
                placeholder="Min 8 characters"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                disabled={loading}
              />
            </div>

            <div>
              <Label htmlFor="reset-confirm-password">Confirm New Password</Label>
              <PasswordInput
                id="reset-confirm-password"
                placeholder="Repeat new password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                disabled={loading}
              />
            </div>

            <div className="flex items-center justify-between pt-2">
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={handleRequestOtp}
                disabled={loading || cooldown > 0}
              >
                <RefreshCw className={`size-3.5 mr-1 ${loading ? "animate-spin" : ""}`} />
                {cooldown > 0 ? `Resend in ${cooldown}s` : "Resend Code"}
              </Button>
              <div className="flex items-center gap-2">
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={onClose}
                  disabled={loading}
                >
                  Cancel
                </Button>
                <Button type="submit" disabled={loading}>
                  {loading ? (
                    <>
                      <Loader2 className="size-4 mr-2 animate-spin" /> Resetting…
                    </>
                  ) : (
                    "Reset Password"
                  )}
                </Button>
              </div>
            </div>
          </form>
        )}

        {step === "success" && (
          <div className="space-y-4 text-center py-4">
            <div className="mx-auto flex size-12 items-center justify-center rounded-full bg-success/15 text-success">
              <CheckCircle2 className="size-8" />
            </div>
            <div>
              <h3 className="text-lg font-semibold text-foreground">Password Reset Successfully</h3>
              <p className="text-xs text-muted-foreground mt-1">
                Your password has been securely updated. You can now log in with your new
                credentials.
              </p>
            </div>
            <Button className="w-full" onClick={onClose}>
              Sign In Now
            </Button>
          </div>
        )}
      </div>
    </div>
  );
}
