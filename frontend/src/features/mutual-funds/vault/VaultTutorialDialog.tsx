import { useEffect, useRef, useState } from "react";
import styles from "./vault.module.css";
import { vaultForwardingCopy, vaultTutorialCopy } from "./vaultCopy";
import { formatTemplate } from "./vaultLogic";
import type { VaultTutorialChapter, VaultTutorialDialogProps } from "./vaultTypes";

function activeChapterIndex(chapters: VaultTutorialChapter[], currentTime: number): number {
  let active = 0;
  for (let i = 0; i < chapters.length; i += 1) {
    if (chapters[i].seconds <= currentTime) {
      active = i;
    }
  }
  return active;
}

export function VaultTutorialDialog({
  data,
  reducedMotion = false,
  onClose,
}: VaultTutorialDialogProps) {
  const dialogRef = useRef<HTMLDivElement | null>(null);
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const openerRef = useRef<HTMLElement | null>(null);
  const [currentTime, setCurrentTime] = useState<number>(data.current_time);
  const [ended, setEnded] = useState<boolean>(data.ended);

  useEffect(() => {
    setCurrentTime(data.current_time);
    setEnded(data.ended);
  }, [data.current_time, data.ended, data.kind]);

  useEffect(() => {
    openerRef.current = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    dialogRef.current?.focus();
    return () => {
      openerRef.current?.focus();
    };
  }, []);

  const currentIdx = activeChapterIndex(data.chapters, currentTime);

  const handleSeek = (seconds: number) => {
    if (videoRef.current) {
      videoRef.current.currentTime = seconds;
    }
    setCurrentTime(seconds);
    setEnded(false);
  };

  const handleWatchAgain = () => {
    const startSeconds = data.chapters[0]?.seconds ?? 0;
    if (videoRef.current) {
      videoRef.current.currentTime = startSeconds;
      void videoRef.current.play();
    }
    setCurrentTime(startSeconds);
    setEnded(false);
  };

  const registrar =
    data.kind === "cams-soa" ? "CAMS" : data.kind === "kfintech-soa" ? "KFintech" : "";

  return (
    <div className={styles.dlgBackdrop}>
      <div
        ref={dialogRef}
        tabIndex={-1}
        data-testid="mf-vault-tutorial"
        role="dialog"
        aria-modal="true"
        aria-labelledby="mf-vault-tutorial-title"
        className={`${styles.dlg} ${styles.tutorialDlg}`}
        onKeyDown={e => {
          if (e.key === "Escape") {
            onClose();
          }
        }}
      >
        <div className={styles.viewerHeader}>
          <div className={styles.dlgHeader}>
            <h2 id="mf-vault-tutorial-title" className={styles.dlgTitle}>
              {data.title}
            </h2>
            <p className={styles.dlgSub}>{vaultTutorialCopy.silent}</p>
          </div>
          <button
            type="button"
            data-clickable=""
            data-effect="open"
            className={`${styles.btnSecondary} ${styles.btnSm}`}
            onClick={onClose}
          >
            {vaultForwardingCopy.close}
          </button>
        </div>

        {reducedMotion && (
          <div className={`${styles.ban} ${styles.banI}`}>
            <div className={styles.banDetail}>{vaultTutorialCopy.reducedMotion}</div>
          </div>
        )}

        <div className={styles.playerWrap}>
          <video
            ref={videoRef}
            src={data.video}
            poster={data.poster}
            controls
            autoPlay={reducedMotion ? undefined : true}
            className={styles.videoPlayer}
            onTimeUpdate={e => setCurrentTime(e.currentTarget.currentTime)}
            onEnded={() => setEnded(true)}
          />
          {ended && (
            <div className={styles.endOverlay}>
              <div className={styles.banTitle}>{vaultTutorialCopy.endTitle}</div>
              {registrar && (
                <div className={styles.banDetail}>
                  {formatTemplate(vaultTutorialCopy.endText, { registrar })}
                </div>
              )}
              <button
                type="button"
                data-clickable=""
                data-effect="open"
                className={styles.btn}
                onClick={handleWatchAgain}
              >
                {vaultTutorialCopy.watchAgain}
              </button>
            </div>
          )}
        </div>

        <div className={styles.chapterList}>
          {data.chapters.map((chapter, index) => {
            const active = index === currentIdx;
            return (
              <button
                key={chapter.id}
                type="button"
                data-testid="mf-vault-tutorial-chapter"
                data-clickable=""
                data-effect="select"
                aria-current={active ? "step" : "false"}
                className={`${styles.chapterBtn} ${active ? styles.chapterBtnActive : ""}`}
                onClick={() => handleSeek(chapter.seconds)}
              >
                {chapter.label}
              </button>
            );
          })}
        </div>

        <div>
          <div className={styles.sectionLabel}>{vaultTutorialCopy.transcript}</div>
          <ol className={styles.transcriptList}>
            {data.chapters.map(chapter => (
              <li key={chapter.id} className={styles.transcriptItem}>
                <strong>{chapter.label}:</strong> {chapter.text}
              </li>
            ))}
          </ol>
        </div>

        <div className={styles.dlgFooter}>
          {data.request_url && (
            <a
              data-testid="mf-vault-tutorial-request"
              href={data.request_url}
              target="_blank"
              rel="noopener noreferrer"
              className={styles.btn}
            >
              {data.request_label ?? data.request_url}
            </a>
          )}
          <button
            type="button"
            data-clickable=""
            data-effect="open"
            className={styles.btnSecondary}
            onClick={onClose}
          >
            {vaultForwardingCopy.close}
          </button>
        </div>
      </div>
    </div>
  );
}
