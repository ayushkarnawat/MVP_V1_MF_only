import { takePendingImportFile } from "../../lib/pendingImportFile";
import { useState } from "react";
import { motion, AnimatePresence, useReducedMotion } from "motion/react";
import { ImportJournalLine } from "../journal/ImportJournalLine";
import { TwoPathImportContainer } from "./TwoPathImportContainer";
import { ParsingIndicator } from "./ParsingIndicator";
import { ImportError } from "./ImportError";
import { ReviewExpiryBanner } from "./ReviewExpiryBanner";
import { useImportOrchestration } from "./useImportOrchestration";
import type { ImportNotice, ImportOutcome } from "./importNotice";
import { isTestEnv } from "@/lib/motion";
import type { UploadSurface } from "@/features/legal/panDisclaimerStore";

interface ImportFlowProps {
  householdMemberId: string;
  onDone?: (notice?: ImportNotice, outcome?: ImportOutcome) => void;
  defaultTab?: "choice" | "request" | "upload" | "history" | "waiting";
  /** Which screen the upload came from, for the PAN disclaimer record. */
  surface?: UploadSurface;
}

export function ImportFlow({ householdMemberId, onDone, defaultTab, surface }: ImportFlowProps) {
  const {
    flow, uploadMessage,
    cancelImport: cancelCurrentImport, upload, dialogs,
  } = useImportOrchestration(householdMemberId, onDone);
  const { stage, preview, error, errorCode } = flow;
  // After a discard, re-mount the upload container straight on the upload form
  // instead of the request/upload choice screen.
  const [initialFile] = useState(takePendingImportFile);
  const [uploadTab, setUploadTab] = useState(initialFile ? "upload" : defaultTab);

  const [uploadKey, setUploadKey] = useState(0);
  const cancelImport = async () => {
    await cancelCurrentImport();
    setRequestCasVersion(0);
    setUploadKey(v => v + 1);
  };
  const [requestCasVersion, setRequestCasVersion] = useState(0);

  const shouldReduceMotion = useReducedMotion() || isTestEnv;

  const handleUpload = async (file: File, password: string) => {
    // Whatever sends the user back to the upload screen (a discard, an expiry, a
    // failed parse), they should land on the form they just used, not the choice screen.
    setUploadTab("upload");
    await upload(file, password);
  };

  const view =
    stage === "upload" || stage === "prompt"
      ? "upload"
      : stage === "notices" || stage === "people" || stage === "fallback"
        ? "waiting"
        : stage === "confirming" ? "parsing" : stage;

  const journalSummary =
    flow.confirmResult?.journal?.find(item => !item.first_import && item.count > 0) ??
    flow.confirmResult?.journal?.[0];

  return (
    <div className="w-full min-h-full flex-1 flex flex-col justify-center items-center my-auto">
      {dialogs}
      {journalSummary && <ImportJournalLine summary={journalSummary} />}

      {(stage === "people" || stage === "fallback") && preview && (
        <div className="w-full px-4 pb-3">
          <ReviewExpiryBanner key={preview.session_id} expiresAt={preview.expires_at} />
        </div>
      )}

      {(["upload", "prompt", "parsing"].includes(stage)) && <div hidden={view !== "upload"} className="w-full">
        {uploadMessage && <p role="status" className="mb-3 text-center text-sm">{uploadMessage}</p>}
        <TwoPathImportContainer key={uploadKey} memberId={householdMemberId} defaultTab={uploadTab} initialFile={uploadKey === 0 ? initialFile : null}
          onUploadSubmit={handleUpload} surface={surface} error={error} errorCode={errorCode}
          requestCasVersion={requestCasVersion} />
      </div>}
      <AnimatePresence mode="wait">
        {view === "parsing" && (
          <motion.div
            key="parsing"
            initial={shouldReduceMotion ? false : { opacity: 0, scale: 0.98 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={shouldReduceMotion ? undefined : { opacity: 0, scale: 0.98 }}
            transition={{ duration: 0.2 }}
            className="w-full flex-1 flex flex-col justify-center items-center my-auto min-h-[calc(100dvh-3rem)] sm:min-h-[520px]"
          >
            <ParsingIndicator />
          </motion.div>
        )}

        {view === "error" && (
          <motion.div
            key="error"
            initial={shouldReduceMotion ? false : { opacity: 0, scale: 0.98 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={shouldReduceMotion ? undefined : { opacity: 0, scale: 0.98 }}
            transition={{ duration: 0.2 }}
            className="w-full flex-1 flex flex-col justify-center items-center my-auto min-h-[calc(100dvh-3rem)] sm:min-h-[520px]"
          >
            <ImportError
              code={errorCode ?? "parse_failed"}
              message={error ?? "Couldn’t reach the server. Check your connection and try again."}
              onUploadAnother={() => void cancelImport()}
              onRequestCas={() => void cancelImport().then(() => setRequestCasVersion(v => v + 1))}
            />
          </motion.div>
        )}

      </AnimatePresence>
    </div>
  );
}
