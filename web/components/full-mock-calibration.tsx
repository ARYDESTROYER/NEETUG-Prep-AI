import { formatActivity } from "@/components/ui";
import type { FullMockCalibration } from "@/lib/contracts";

export function FullMockCalibrationCard({ calibration }: { calibration: FullMockCalibration }) {
  const required = calibration.required_mock_count_for_forecast;
  return (
    <section className={`mock-calibration ${calibration.can_inform_forecast ? "active" : "observing"}`}>
      <header>
        <div><p className="eyebrow">Full-mock calibration</p><h2>{formatActivity(calibration.status)}</h2></div>
        <strong>{calibration.eligible_mock_count}/{required}<span>eligible mocks</span></strong>
      </header>
      <dl>
        <div><dt>Latest observed</dt><dd>{calibration.latest_observed_score === null ? "—" : `${Math.round(calibration.latest_observed_score)} marks`}</dd></div>
        <div><dt>Recent weighted signal</dt><dd>{calibration.recent_weighted_score === null ? "—" : `${Math.round(calibration.recent_weighted_score)} marks`}</dd></div>
        <div><dt>Forecast role</dt><dd>{calibration.can_inform_forecast ? formatActivity(calibration.forecast_role) : `Starts after ${required} eligible mocks`}</dd></div>
      </dl>
      <p>{calibration.disclosure}</p>
    </section>
  );
}
