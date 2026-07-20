"use client";

import { useEffect, useRef, type ReactNode } from "react";

export function ManagedDialog({
  children,
  labelledBy,
  describedBy,
  onClose,
  dismissible = true,
}: {
  children: ReactNode;
  labelledBy: string;
  describedBy: string;
  onClose: () => void;
  dismissible?: boolean;
}) {
  const dialog = useRef<HTMLDivElement>(null);
  const onCloseRef = useRef(onClose);

  useEffect(() => {
    onCloseRef.current = onClose;
  }, [onClose]);

  useEffect(() => {
    const previouslyFocused = document.activeElement instanceof HTMLElement
      ? document.activeElement
      : null;
    const node = dialog.current;
    if (!node) return;
    const focusable = Array.from(
      node.querySelectorAll<HTMLElement>(
        'button:not([disabled]), a[href], input:not([disabled]), [tabindex]:not([tabindex="-1"])',
      ),
    );
    (node.querySelector<HTMLElement>("[data-autofocus]") ?? focusable[0] ?? node).focus();

    const manageFocus = (event: KeyboardEvent) => {
      if (event.key === "Escape" && dismissible) {
        event.preventDefault();
        onCloseRef.current();
        return;
      }
      if (event.key !== "Tab" || focusable.length === 0) return;
      const first = focusable[0];
      const last = focusable[focusable.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    };
    node.addEventListener("keydown", manageFocus);
    return () => {
      node.removeEventListener("keydown", manageFocus);
      previouslyFocused?.focus();
    };
  }, [dismissible]);

  return (
    <div className="modal-backdrop">
      <div
        ref={dialog}
        className="confirm-dialog"
        role="dialog"
        aria-modal="true"
        aria-labelledby={labelledBy}
        aria-describedby={describedBy}
        tabIndex={-1}
      >
        {children}
      </div>
    </div>
  );
}
