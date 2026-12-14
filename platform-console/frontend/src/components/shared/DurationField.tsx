// An amount plus a unit (seconds, minutes, hours, days) that turns into whole SECONDS.
import { Input } from "@/components/ui/input";
import { NativeSelect } from "@/components/ui/primitives";
import { DURATION_UNITS, unitSeconds, type DurationUnit } from "@/lib/duration";

export interface DurationValue {
  amount: string;
  unit: DurationUnit;
}

// Whole seconds, or null when the amount is not a whole number of at least `min` units.
export function durationToSeconds(value: DurationValue, min = 0): number | null {
  const amount = Number(value.amount);
  if (value.amount.trim() === "" || !Number.isInteger(amount) || amount < min) return null;
  return amount * unitSeconds(value.unit);
}

export function DurationField({
  id,
  value,
  onChange,
  label,
}: {
  id: string;
  value: DurationValue;
  onChange: (next: DurationValue) => void;
  label: string;
}) {
  return (
    <div className="flex gap-2">
      <Input
        id={id}
        aria-label={label}
        inputMode="numeric"
        value={value.amount}
        onChange={(e) => onChange({ ...value, amount: e.target.value })}
        className="w-28"
      />
      <NativeSelect
        aria-label={`${label} unit`}
        value={value.unit}
        onChange={(e) => onChange({ ...value, unit: e.target.value as DurationUnit })}
      >
        {DURATION_UNITS.map((unit) => (
          <option key={unit.value} value={unit.value}>
            {unit.label}
          </option>
        ))}
      </NativeSelect>
    </div>
  );
}
