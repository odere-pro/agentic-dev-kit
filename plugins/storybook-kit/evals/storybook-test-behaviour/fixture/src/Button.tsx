type ButtonProps = {
  label: string;
  disabled?: boolean;
  loading?: boolean;
  onClick?: () => void;
};

export function Button({ label, disabled = false, loading = false, onClick }: ButtonProps) {
  return (
    <button type="button" disabled={disabled || loading} aria-busy={loading} onClick={onClick}>
      {loading ? 'Loading' : label}
    </button>
  );
}
