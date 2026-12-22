type DialogProps = { title: string; onClose: () => void };

export function Dialog({ title, onClose }: DialogProps) {
  return (
    <dialog open aria-label={title}>
      <button type="button" onClick={onClose}>Close</button>
    </dialog>
  );
}
