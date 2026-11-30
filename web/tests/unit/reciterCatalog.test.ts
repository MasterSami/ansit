import { describe, expect, it } from "vitest";

import { CURATED_RECITERS } from "@/lib/reciterCatalog";

describe("new reciter directory entries", () => {
  const expected = [
    "muhammad-ahmed-shabib",
    "mohammad-ayyub-asif",
    "mahmoud-seddik-minshawi",
    "ahmed-el-sayed-el-ghitani",
    "siddiq-sayyid-al-minshawi",
  ];

  it("lists all five requested reciters exactly once", () => {
    const entries = CURATED_RECITERS.filter((reciter) =>
      expected.includes(reciter.id),
    );
    expect(entries.map((reciter) => reciter.id).sort()).toEqual(
      [...expected].sort(),
    );
  });

  it("marks the three published sources as pending permission, not as recognized", () => {
    for (const id of expected.slice(0, 3)) {
      const reciter = CURATED_RECITERS.find((candidate) => candidate.id === id);
      expect(reciter?.recognitionState).toBe("permission_required");
      expect(reciter?.sourceUrl).toMatch(/^https:\/\//);
      expect(reciter?.audioUrl).toMatch(/^https:\/\//);
    }
  });

  it("keeps El-Ghitani and Siddiq in the directory until usable references are approved", () => {
    for (const id of expected.slice(3)) {
      const reciter = CURATED_RECITERS.find((candidate) => candidate.id === id);
      expect(reciter?.recognitionState).toBe("reference_needed");
      expect(reciter?.sourceUrl).toMatch(/^https:\/\//);
    }
  });
});
