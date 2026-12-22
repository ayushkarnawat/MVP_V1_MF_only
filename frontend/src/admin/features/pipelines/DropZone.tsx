import { useRef, useState } from "react";
import { u5bCopy } from "./panel/copy/U5b";
import "./pipelinesView.css";

export interface DropZoneProps {
  onFiles: (files: File[]) => void;
  disabled?: boolean;
}

export function DropZone({ onFiles, disabled = false }: DropZoneProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const dragDepthRef = useRef(0);
  const [dragging, setDragging] = useState(false);

  const handleDragEnter = (event: React.DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    if (disabled) return;
    dragDepthRef.current += 1;
    setDragging(true);
  };

  const handleDragOver = (event: React.DragEvent<HTMLDivElement>) => {
    event.preventDefault();
  };

  const handleDragLeave = (event: React.DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    if (disabled) return;
    dragDepthRef.current = Math.max(0, dragDepthRef.current - 1);
    if (dragDepthRef.current === 0) {
      setDragging(false);
    }
  };

  const handleDrop = (event: React.DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    event.stopPropagation();
    dragDepthRef.current = 0;
    setDragging(false);
    if (disabled) return;
    const files = Array.from(event.dataTransfer?.files ?? []);
    if (files.length === 0) return;
    onFiles(files);
  };

  const handleInputChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(event.target.files ?? []);
    event.target.value = "";
    if (disabled || files.length === 0) return;
    onFiles(files);
  };

  const className = [
    "amc-drop-zone",
    dragging ? "amc-drop-active" : "",
    disabled ? "amc-drop-disabled" : "",
  ]
    .filter(Boolean)
    .join(" ");

  return (
    <div
      className={className}
      data-testid="amc-drop"
      onDragEnter={handleDragEnter}
      onDragOver={handleDragOver}
      onDragLeave={handleDragLeave}
      onDrop={handleDrop}
    >
      <input
        ref={inputRef}
        type="file"
        multiple
        accept=".xlsx,.xls,.zip,.pdf"
        hidden
        disabled={disabled}
        data-testid="amc-drop-input"
        onChange={handleInputChange}
      />
      <div>{u5bCopy.dropTitle}</div>
      <div className="amc-mu2 amc-drop-sub">
        {u5bCopy.dropHintPrefix}
        <button
          type="button"
          className="amc-drop-choose"
          data-clickable=""
          data-effect="choose-files"
          data-testid="amc-drop-choose"
          disabled={disabled}
          onClick={() => inputRef.current?.click()}
        >
          {u5bCopy.dropChooseFiles}
        </button>
      </div>
    </div>
  );
}
