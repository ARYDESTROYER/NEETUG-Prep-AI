import Link from "next/link";
import { PublicHeader } from "@/components/brand";

export default function Home() {
  return (
    <div className="public-page">
      <PublicHeader />
      <main id="main-content">
        <section className="hero">
          <div className="hero-copy">
            <p className="eyebrow">Personal NEET-PG preparation, grounded in your evidence</p>
            <h1>Study what will move your score. <em>Know why.</em></h1>
            <p className="hero-lead">
              Begin with a ten-minute diagnostic. Clarity turns each independent answer into a focused next lesson, a fresh retest, and a plan that changes as you do.
            </p>
            <div className="button-row">
              <Link className="button button-primary" href="/try">Start without an account</Link>
              <Link className="button button-quiet" href="/register">Create an account</Link>
            </div>
            <p className="fine-print">Guest progress stays tied to this browser until you claim it. AI teaching is optional and requires explicit consent.</p>
          </div>
          <div className="hero-editorial" aria-label="Example of a focused learning path">
            <div className="editorial-head">
              <span>Example next action</span>
              <span>18 min</span>
            </div>
            <p className="editorial-kicker">Cardiovascular physiology</p>
            <h2>Rebuild the pressure–volume loop before another timed set.</h2>
            <p>A short source-backed lesson comes first. An unassisted transfer check follows after spacing.</p>
            <div className="path-lines" aria-hidden="true">
              <span className="done" />
              <span className="current" />
              <span />
              <span />
            </div>
            <dl>
              <div><dt>Why now</dt><dd>Repeated misconception + meaningful exam relevance</dd></div>
              <div><dt>Forecast</dt><dd>Locked until evidence is broad enough</dd></div>
            </dl>
          </div>
        </section>

        <section className="method" id="method">
          <div className="section-heading">
            <p className="eyebrow">A quieter preparation system</p>
            <h2>One next action, with the reasoning attached.</h2>
            <p>No wall of recommendations. Your plan keeps future reviews visible while today stays intentionally narrow.</p>
          </div>
          <ol className="method-list">
            <li><span>01</span><div><h3>Measure broadly</h3><p>The Pathfinder samples fundamentals and distinguishes omissions, pacing, fragile confidence, and knowledge gaps.</p></div></li>
            <li><span>02</span><div><h3>Teach the boundary</h3><p>Source-backed material and evidence links explain the smallest prerequisite that unlocks the weak concept.</p></div></li>
            <li><span>03</span><div><h3>Verify independently</h3><p>Fresh, unassisted questions—not assisted practice—drive readiness forecasts and mistake resolution.</p></div></li>
            <li><span>04</span><div><h3>Rebalance honestly</h3><p>Weightage informs priority, while low-return stagnant areas can move to sentinel review instead of consuming every day.</p></div></li>
          </ol>
        </section>

        <section className="evidence-section" id="evidence">
          <div>
            <p className="eyebrow">Evidence policy</p>
            <h2>Progress without false precision.</h2>
          </div>
          <div className="evidence-grid">
            <article><h3>Forecasts earn their visibility</h3><p>Expected marks remain locked until enough concepts have fresh independent evidence. Ranges are provisional, never rank promises.</p></article>
            <article><h3>Question quality is fail-closed</h3><p>If the configured content mode cannot supply enough eligible items, the test does not silently invent replacements.</p></article>
            <article><h3>The full mock stays yours</h3><p>Take a current full mock whenever you choose. The daily plan will not hide its true uninterrupted time cost.</p></article>
          </div>
        </section>

        <section className="closing-cta">
          <p className="eyebrow">Begin with evidence</p>
          <h2>Ten minutes to make the next study hour specific.</h2>
          <Link className="button button-primary" href="/try">Take the Pathfinder</Link>
        </section>
      </main>
      <footer className="public-footer"><WordFooter /></footer>
    </div>
  );
}

function WordFooter() {
  return <><span>Clarity NEET-PG</span><p>Educational preparation only. Exam weightage estimates are labelled by provenance.</p><Link href="/login">Sign in</Link></>;
}
