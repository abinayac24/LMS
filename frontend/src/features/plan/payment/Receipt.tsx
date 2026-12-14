import { motion } from "framer-motion";
import type { PaidDetails, StageOrder } from "./types";

/** The receipt paper that slides out from behind the card. Every value is server-verified data. */
export function Receipt({
  order,
  details,
  reduced,
}: {
  order: StageOrder;
  details: PaidDetails;
  reduced: boolean;
}) {
  const when = new Date(details.paidAt);
  return (
    <div className="ps-receipt-mask">
      <motion.div
        className="ps-receipt"
        initial={{ y: reduced ? -350 : 0 }}
        animate={{ y: -350 }}
        transition={reduced ? { duration: 0 } : { delay: 0.1, type: "spring", damping: 15, stiffness: 70 }}
      >
        <div className="ps-receipt-logo">PAYMENT RECEIPT</div>
        <div className="ps-receipt-dashed" />
        <div className="ps-receipt-row">
          <span>Date:</span>
          <span>{when.toLocaleDateString()}</span>
        </div>
        <div className="ps-receipt-row">
          <span>Time:</span>
          <span>{when.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}</span>
        </div>
        <div className="ps-receipt-dashed" />
        <div className="ps-receipt-row">
          <span>Name:</span>
          <span>{order.institution}</span>
        </div>
        <div className="ps-receipt-row">
          <span>Amount:</span>
          <strong>{order.total}</strong>
        </div>
        <div className="ps-receipt-row">
          <span>{details.methodLabel}:</span>
          <span>{details.methodDetail}</span>
        </div>
        <div className="ps-receipt-dashed" />
        <div className="ps-receipt-barcode" aria-hidden="true">
          ||| | |||| | ||| |||| || |
        </div>
        <div className="ps-receipt-footer">
          {details.invoiceNumber ? `${details.invoiceNumber} · ` : ""}
          {details.reference}
        </div>
      </motion.div>
    </div>
  );
}
