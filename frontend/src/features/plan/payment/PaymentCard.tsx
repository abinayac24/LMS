import type { StageOrder } from "./types";

/**
 * The card visual from the prototype. In the prototype the payer types into it; here card entry
 * happens inside the gateway's hosted window, so the card shows WHAT is being paid instead:
 * the invoice (or "Proforma"), the institution and the amount. No card data exists here.
 */
export function PaymentCard({
  order,
  animating,
  invoiceNumber,
}: {
  order: StageOrder;
  animating: boolean;
  invoiceNumber?: string | null;
}) {
  const invoice = invoiceNumber ?? order.invoiceNumber;
  return (
    <div className="ps-card-inner">
      <div className="ps-card-face ps-card-front">
        <div className="ps-card-top">
          <div className="ps-chip" />
          <svg
            className={`ps-wifi ${animating ? "animating" : ""}`}
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            aria-hidden="true"
          >
            <path className="ps-wave-3" d="M1.42 9a16 16 0 0 1 21.16 0" />
            <path className="ps-wave-2" d="M5 12.55a11 11 0 0 1 14.08 0" />
            <path className="ps-wave-1" d="M8.53 16.11a6 6 0 0 1 6.95 0" />
            <circle className="ps-wave-dot" cx="12" cy="20" r="1" fill="currentColor" />
          </svg>
        </div>
        <div>
          <div className="ps-card-label" style={{ marginTop: 12 }}>
            {invoice ? "INVOICE" : "ORDER"}
          </div>
          <div className="ps-card-number">{invoice ?? "PROFORMA"}</div>
        </div>
        <div className="ps-card-row">
          <div className="ps-card-group">
            <div className="ps-card-label">INSTITUTION</div>
            <div className="ps-card-value">{order.institution}</div>
          </div>
          <div className="ps-card-group" style={{ textAlign: "center" }}>
            <div className="ps-card-label">AMOUNT</div>
            <div className="ps-card-value">{order.total}</div>
          </div>
          <div className="ps-card-logo">AgnoHire</div>
        </div>
      </div>
    </div>
  );
}
