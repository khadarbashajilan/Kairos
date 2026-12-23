/** Public home page. One screen, built around a planet that visitors can turn. */
import { useEffect, useState } from "react";
import { ButtonLink } from "../../shared/ui/controls";
import { PageHeader } from "../../shared/ui/PageHeader";
import type { LandmarkId } from "../../shared/world/landmarkIds";
import { WorldSky } from "../../shared/world/WorldSky";
import { WorldStage } from "../../shared/world/WorldStage";
import { useSession } from "../auth/useSession";
import { FeaturePicker } from "./FeaturePicker";
import "./landing.css";

/**
 * Introduces Kairos, and gives signed-in users a way back to their notes.
 * The planet and the feature picker share one selection, so either can change it.
 */
export function LandingPage() {
  const { session } = useSession();
  const signedIn = session.status === "signedIn";
  const [landmark, setLandmark] = useState<LandmarkId>("notes");

  useEffect(() => {
    document.title = "Kairos · Personal productivity workspace";
  }, []);

  return (
    <WorldSky landmark={landmark} className="landing">
      <PageHeader>
        {signedIn
          ? <span className="account-email">{session.account.email}</span>
          : <ButtonLink variant="secondary" to="/login">Sign in</ButtonLink>}
      </PageHeader>
      <main className="landing-main">
        <div className="landing-copy">
          <h1>Plan your day. Get it done.</h1>
          <p>Kairos is a productivity workspace that brings your notes, tasks and daily schedule together.</p>
          {signedIn
            ? <ButtonLink to="/notes">Open your notes</ButtonLink>
            : <ButtonLink to="/register">Create an account</ButtonLink>}
        </div>
        <WorldStage landmark={landmark} onLandmarkChange={setLandmark} className="landing-world" />
        <FeaturePicker selected={landmark} onSelect={setLandmark} />
      </main>
    </WorldSky>
  );
}
