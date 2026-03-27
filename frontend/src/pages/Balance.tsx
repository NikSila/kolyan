import { useState, useEffect } from "react";
import { getBalance, topUp } from "../api/client";

interface Payment {
  id: number;
  amount: number;
  status: string;
  created_at: string;
}

const topUpAmounts = [100, 300, 500, 1000] as const;

const statusLabels: Record<string, { text: string; color: string }> = {
  pending: { text: "Ожидание", color: "text-yellow-400" },
  confirmed: { text: "Подтверждён", color: "text-green-400" },
  rejected: { text: "Отклонён", color: "text-red-400" },
};

export default function Balance() {
  const [balance, setBalance] = useState<number | null>(null);
  const [payments, setPayments] = useState<Payment[]>([]);
  const [loading, setLoading] = useState(true);
  const [topUpLoading, setTopUpLoading] = useState<number | null>(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    getBalance()
      .then((data) => {
        setBalance(data.balance);
        setPayments(data.payments);
      })
      .catch(() => setError("Не удалось загрузить баланс"))
      .finally(() => setLoading(false));
  }, []);

  const handleTopUp = async (amount: number) => {
    setTopUpLoading(amount);
    setError("");
    setMessage("");

    try {
      const result = await topUp({ amount });

      if (result.payment_url) {
        window.open(result.payment_url, "_blank");
      }

      setMessage("Ожидание подтверждения оплаты…");

      setPayments((prev) => [
        {
          id: result.payment_id,
          amount: result.amount,
          status: "pending",
          created_at: new Date().toISOString(),
        },
        ...prev,
      ]);
    } catch {
      setError("Ошибка при создании платежа");
    } finally {
      setTopUpLoading(null);
    }
  };

  const formatDate = (iso: string) =>
    new Date(iso).toLocaleDateString("ru-RU", {
      day: "numeric",
      month: "short",
      hour: "2-digit",
      minute: "2-digit",
    });

  return (
    <div className="space-y-5">
      <h2 className="text-lg font-bold text-white">Баланс</h2>

      {/* Balance display */}
      <div className="flex flex-col items-center rounded-xl bg-[#16161f] py-6">
        {loading ? (
          <p className="text-sm text-[#8a8a9a]">Загрузка…</p>
        ) : (
          <>
            <p className="text-4xl font-bold text-white">
              {balance ?? 0}
              <span className="text-xl text-[#8a8a9a]">₽</span>
            </p>
            <p className="mt-1 text-xs text-[#8a8a9a]">Текущий баланс</p>
          </>
        )}
      </div>

      {error && (
        <p className="rounded-lg bg-red-500/10 px-3 py-2 text-xs text-red-400">
          {error}
        </p>
      )}

      {message && (
        <p className="rounded-lg bg-yellow-500/10 px-3 py-2 text-xs text-yellow-400">
          {message}
        </p>
      )}

      {/* Top-up buttons */}
      <div className="grid grid-cols-2 gap-3">
        {topUpAmounts.map((amount) => (
          <button
            key={amount}
            onClick={() => handleTopUp(amount)}
            disabled={topUpLoading !== null}
            className="relative rounded-xl bg-[#16161f] px-4 py-3 text-center transition-colors active:bg-[#1e1e2e] disabled:opacity-50"
          >
            {topUpLoading === amount ? (
              <span className="text-sm text-[#8a8a9a]">Загрузка…</span>
            ) : (
              <>
                <p className="text-lg font-bold text-white">{amount}₽</p>
                <p className="text-[10px] text-[#8a8a9a]">Пополнить</p>
              </>
            )}
          </button>
        ))}
      </div>

      {/* Payment history */}
      <section>
        <h3 className="mb-3 text-sm font-semibold text-[#8a8a9a]">
          ИСТОРИЯ ПЛАТЕЖЕЙ
        </h3>

        {payments.length === 0 ? (
          <p className="text-center text-sm text-[#8a8a9a]">
            Нет платежей
          </p>
        ) : (
          <div className="space-y-2">
            {payments.map((p) => {
              const st = statusLabels[p.status] ?? {
                text: p.status,
                color: "text-[#8a8a9a]",
              };
              return (
                <div
                  key={p.id}
                  className="flex items-center justify-between rounded-xl bg-[#16161f] px-3 py-2.5"
                >
                  <div>
                    <p className="text-sm font-medium text-[#e0e0e0]">
                      +{p.amount}₽
                    </p>
                    <p className="text-[10px] text-[#8a8a9a]">
                      {formatDate(p.created_at)}
                    </p>
                  </div>
                  <span className={`text-xs font-medium ${st.color}`}>
                    {st.text}
                  </span>
                </div>
              );
            })}
          </div>
        )}
      </section>
    </div>
  );
}
