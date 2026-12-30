import { test, expect } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { MemoryRouter } from "react-router-dom";
import { VerificationResult } from "./Workflow";
import type { Result } from "./api";

test.each([true, false])(
  "result follows backend accepted=%s even at identical display precision",
  (accepted) => {
    const threshold = 0.7984293699264526;
    const result: Result = {
      threshold,
      score: accepted ? threshold : threshold - Number.EPSILON,
      accepted,
      policy: "security",
      policy_version: "v1",
      verification_id: "fixture",
      profile_id: "fixture",
      timestamp: 1,
      model: "phase6/xgb7",
      duration_ms: 1,
      message: "",
      summary: {},
    };
    const html = renderToStaticMarkup(
      <MemoryRouter>
        <VerificationResult
          result={result}
          profile="Fixture"
          again={() => {}}
        />
      </MemoryRouter>,
    );
    expect(html).toContain(accepted ? "result accept" : "result reject");
    expect(html).toContain(
      accepted ? "Behavioral match" : "Behavioral mismatch",
    );
    expect(html).toContain(accepted ? "Accepted" : "Rejected");
    expect(html).toContain("Security mode · v1");
    expect(html).toContain("Score 0.7984");
    expect(html).toContain("Required threshold 0.7984");
    expect(html).toContain("rotate(" + (180 * threshold - 90) + " 130 130)");
    if (!accepted)
      expect(html).toContain(
        "Your typing pattern differs from the enrolled behavioral profile.",
      );
  },
);
