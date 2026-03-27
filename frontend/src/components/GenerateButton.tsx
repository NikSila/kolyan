interface Props {
  label: string;
  cost: number;
  onClick: () => void;
  loading?: boolean;
  disabled?: boolean;
}

export default function GenerateButton({
  label,
  cost,
  onClick,
  loading = false,
  disabled = false,
}: Props) {
  return (
    <button
      onClick={onClick}
      disabled={disabled || loading}
      className="relative w-full overflow-hidden rounded-xl bg-gradient-to-r from-[#6c5ce7] to-[#a29bfe] px-5 py-3 text-sm font-semibold text-white shadow-lg shadow-[#6c5ce7]/20 transition-all active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-50"
    >
      {loading ? (
        <span className="flex items-center justify-center gap-2">
          <svg
            className="h-4 w-4 animate-spin"
            viewBox="0 0 24 24"
            fill="none"
          >
            <circle
              className="opacity-25"
              cx="12"
              cy="12"
              r="10"
              stroke="currentColor"
              strokeWidth="4"
            />
            <path
              className="opacity-75"
              fill="currentColor"
              d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"
            />
          </svg>
          Генерация…
        </span>
      ) : (
        <span>
          {label} · {cost}₽
        </span>
      )}
    </button>
  );
}
