"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";

type NotificationVariant = "info" | "success" | "error";

type Notification = {
  id: string;
  title?: string;
  message: string;
  variant: NotificationVariant;
};

type NotifyInput = {
  title?: string;
  message: string;
  variant?: NotificationVariant;
};

type NotificationContextValue = {
  notify: (input: NotifyInput) => void;
  success: (message: string, title?: string) => void;
  error: (message: string, title?: string) => void;
  info: (message: string, title?: string) => void;
};

const NotificationContext = createContext<NotificationContextValue | null>(null);

function createId(): string {
  return `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
}

export function NotificationProvider({ children }: { children: React.ReactNode }) {
  const [notifications, setNotifications] = useState<Notification[]>([]);

  const removeNotification = useCallback((id: string) => {
    setNotifications((current) => current.filter((item) => item.id !== id));
  }, []);

  const notify = useCallback((input: NotifyInput) => {
    const id = createId();
    const notification: Notification = {
      id,
      title: input.title,
      message: input.message,
      variant: input.variant || "info",
    };

    setNotifications((current) => [notification, ...current].slice(0, 4));
    window.setTimeout(() => {
      removeNotification(id);
    }, 4500);
  }, [removeNotification]);

  const value = useMemo<NotificationContextValue>(() => ({
    notify,
    success: (message: string, title?: string) => notify({ message, title, variant: "success" }),
    error: (message: string, title?: string) => notify({ message, title, variant: "error" }),
    info: (message: string, title?: string) => notify({ message, title, variant: "info" }),
  }), [notify]);

  const variantClasses: Record<NotificationVariant, string> = {
    info: "border-blue-200 bg-blue-50 text-blue-800",
    success: "border-green-200 bg-green-50 text-green-800",
    error: "border-red-200 bg-red-50 text-red-800",
  };

  return (
    <NotificationContext.Provider value={value}>
      {children}
      <div className="fixed right-4 top-4 z-50 flex w-full max-w-sm flex-col gap-3 pointer-events-none">
        {notifications.map((notification) => (
          <div
            key={notification.id}
            className={`pointer-events-auto rounded-xl border px-4 py-3 shadow-lg backdrop-blur ${variantClasses[notification.variant]}`}
          >
            {notification.title && (
              <div className="mb-1 text-sm font-semibold">{notification.title}</div>
            )}
            <div className="text-sm">{notification.message}</div>
          </div>
        ))}
      </div>
    </NotificationContext.Provider>
  );
}

export function useNotifications(): NotificationContextValue {
  const context = useContext(NotificationContext);
  if (!context) {
    throw new Error("useNotifications must be used within a NotificationProvider");
  }
  return context;
}
