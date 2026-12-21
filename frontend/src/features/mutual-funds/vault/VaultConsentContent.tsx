import styles from "./vault.module.css";

export function VaultConsentContent({ content }: { content: string }) {
  return <div>{content.split(/\n\s*\n/).map((block, index) => {
    if (block.startsWith("**") && block.endsWith("**")) return <h3 className={styles.sourceTitle} key={index}>{block.slice(2, -2)}</h3>;
    if (block.startsWith("- ")) return <ul className={styles.consentList} key={index}>{block.split("\n").map((line, i) => <li key={i}>{line.replace(/^- /, "")}</li>)}</ul>;
    return <p key={index}>{block}</p>;
  })}</div>;
}
