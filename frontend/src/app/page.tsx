"use client";

import Link from "next/link";
import { useState } from "react";
import Navbar from "@/components/Navbar";

const steps = [
  {
    title: "Bring the agreement",
    description: "Upload a PDF or Word document to begin.",
  },
  {
    title: "Review the risks",
    description: "See the clauses that may need attention and why.",
  },
  {
    title: "Decide what to ask",
    description: "Use the findings to prepare clearer questions before signing.",
  },
];

export default function Home() {
  const [revealed, setRevealed] = useState(false);

  return (
    <main className="landing-page">
      <Navbar />

      <section className="landing-hero">
        <div className="landing-hero-inner">
          <h1>See what your contract isn&apos;t telling you.</h1>

          <div className={`sample-agreement ${revealed ? "sample-agreement-revealed" : ""}`}>
            <div className="sample-document">
              <div className="sample-document-top">
                <span className="sample-document-label">Sample agreement</span>
                <span className="sample-document-page">SERVICE AGREEMENT</span>
              </div>
              <h2>Service Agreement</h2>
              <p className="sample-document-intro">Selected terms and conditions</p>

              <section className="sample-clause">
                <h3>4. Liability</h3>
                <p>
                  The Service Provider&apos;s{" "}
                  <mark className={revealed ? "risk-highlight is-visible" : "risk-highlight"}>
                    total liability under this Agreement shall be unlimited
                  </mark>
                  .
                </p>
                {revealed && (
                  <aside className="sample-margin-note">
                    No cap on damages. Ask for a defined limit.
                  </aside>
                )}
              </section>

              <section className="sample-clause">
                <h3>7. Termination</h3>
                <p>
                  Either party may terminate this Agreement by giving{" "}
                  <mark className={revealed ? "risk-highlight is-visible" : "risk-highlight"}>
                    written notice at any time, without a cure period
                  </mark>
                  .
                </p>
                {revealed && (
                  <aside className="sample-margin-note">
                    No opportunity to fix a breach before termination.
                  </aside>
                )}
              </section>

              <section className="sample-clause">
                <h3>9. Indemnity</h3>
                <p>
                  The Client shall{" "}
                  <mark className={revealed ? "risk-highlight is-visible" : "risk-highlight"}>
                    indemnify the Provider against all claims and losses
                  </mark>
                  .
                </p>
                {revealed && (
                  <aside className="sample-margin-note">
                    Broad, one-way indemnity. Narrow the scope and add limits.
                  </aside>
                )}
              </section>

              {revealed && (
                <section className="sample-missing-protection">
                  <span>Missing protection</span>
                  <p>
                    Neither party is required to notify the other promptly of a
                    security incident or cooperate in its investigation.
                  </p>
                </section>
              )}

              <div className="sample-document-signoff">
                <span>Sample extract · Illustrative wording only</span>
                <span>Page 1 of 1</span>
              </div>
            </div>
          </div>

          <button
            type="button"
            className="show-hidden-button"
            aria-expanded={revealed}
            onClick={() => setRevealed((current) => !current)}
          >
            {revealed ? "Hide what’s hidden" : "Show what’s hidden"}
          </button>
          <Link href="/workspace" className="landing-primary-button">
            Analyse a contract
          </Link>
        </div>
      </section>

      <section id="how-it-works" className="landing-process">
        <div className="landing-section-inner">
          <h2>How it works</h2>
          <div className="landing-steps">
            {steps.map((step, index) => (
              <article className="landing-step" key={step.title}>
                <span className="step-index">{index + 1}</span>
                <h3>{step.title}</h3>
                <p>{step.description}</p>
              </article>
            ))}
          </div>

        </div>
      </section>

      <footer className="site-footer">
        <div className="footer-brand">
          <Link href="/" className="brand">
            <img src="/logo.svg" alt="" width="32" height="32" />
            <span>Ghost Contracts</span>
          </Link>
        </div>
        <p className="footer-disclaimer">
          AI-assisted contract review. Not a substitute for legal advice.
        </p>
      </footer>
    </main>
  );
}
