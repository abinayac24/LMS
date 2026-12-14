import { expect, it } from "vitest";

import { niceScale } from "@/components/shared/charts/LineChart";
import { bucketLabel, formatChange, formatStorage, parseRange } from "@/modules/analytics/format";

it("parses the range from the URL and falls back to All Time", () => {
  expect(parseRange("30d")).toBe("30d");
  expect(parseRange("1y")).toBe("1y");
  expect(parseRange("bogus")).toBe("all");
  expect(parseRange(null)).toBe("all");
});

it("words changes, storage and bucket labels", () => {
  expect(formatChange(12.34)).toBe("+12.3%");
  expect(formatChange(-5)).toBe("-5.0%");
  expect(formatStorage(0.5)).toBe("0.5 GB");
  expect(formatStorage(2048)).toBe("2.00 TB");
  expect(bucketLabel("not-a-date", "day")).toBe("not-a-date");
});

it("rounds the chart axis up to friendly numbers", () => {
  expect(niceScale(0)).toEqual({ top: 4, step: 1 });
  const { top, step } = niceScale(23_400);
  expect(top).toBeGreaterThanOrEqual(23_400);
  expect(top).toBe(step * 4);
});
