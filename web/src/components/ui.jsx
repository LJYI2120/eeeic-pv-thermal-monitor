import * as DialogPrimitive from "@radix-ui/react-dialog";
import * as SwitchPrimitive from "@radix-ui/react-switch";
import * as TabsPrimitive from "@radix-ui/react-tabs";
import { X } from "lucide-react";
import { cn } from "../lib/utils";

export function Card({ className, children, ...props }) {
  return (
    <section className={cn("glass-panel", className)} {...props}>
      {children}
    </section>
  );
}

export function CardHeader({ className, children }) {
  return <div className={cn("flex items-start justify-between gap-3 px-5 pt-5", className)}>{children}</div>;
}

export function CardTitle({ className, children }) {
  return <h2 className={cn("text-[15px] font-semibold tracking-wide text-slate-100", className)}>{children}</h2>;
}

export function CardDescription({ className, children }) {
  return <p className={cn("mt-1 text-xs leading-5 text-slate-400", className)}>{children}</p>;
}

export function CardContent({ className, children }) {
  return <div className={cn("px-5 pb-5 pt-4", className)}>{children}</div>;
}

const buttonVariants = {
  primary: "border-blue-500/50 bg-blue-500/90 text-white hover:bg-blue-400 active:bg-blue-600",
  success: "border-emerald-500/45 bg-emerald-500/16 text-emerald-300 hover:bg-emerald-500/24",
  secondary: "border-slate-600/65 bg-slate-800/55 text-slate-200 hover:border-slate-500 hover:bg-slate-700/65",
  danger: "border-red-500/45 bg-red-500/12 text-red-300 hover:bg-red-500/20",
  ghost: "border-transparent bg-transparent text-slate-400 hover:bg-slate-800/55 hover:text-slate-100",
};

export function Button({ className, variant = "secondary", children, ...props }) {
  return (
    <button
      className={cn(
        "inline-flex h-10 items-center justify-center gap-2 rounded-lg border px-4 text-sm font-medium transition duration-200 ease-out disabled:cursor-not-allowed disabled:opacity-45",
        buttonVariants[variant],
        className,
      )}
      {...props}
    >
      {children}
    </button>
  );
}

export function Input({ className, ...props }) {
  return (
    <input
      className={cn(
        "h-10 w-full rounded-lg border border-slate-700/70 bg-slate-950/40 px-3 text-sm text-slate-100 placeholder:text-slate-600 transition focus:border-blue-500/80 focus:bg-slate-900/60 focus:outline-none",
        className,
      )}
      {...props}
    />
  );
}

export function NativeSelect({ className, children, ...props }) {
  return (
    <select
      className={cn(
        "h-10 w-full appearance-none rounded-lg border border-slate-700/70 bg-slate-950/45 px-3 text-sm text-slate-100 transition focus:border-blue-500/80 focus:outline-none",
        className,
      )}
      {...props}
    >
      {children}
    </select>
  );
}

export function Badge({ className, variant = "neutral", children }) {
  const colors = {
    neutral: "border-slate-600/55 bg-slate-800/60 text-slate-300",
    blue: "border-blue-500/35 bg-blue-500/10 text-blue-300",
    green: "border-emerald-500/35 bg-emerald-500/10 text-emerald-300",
    orange: "border-orange-500/35 bg-orange-500/10 text-orange-300",
    red: "border-red-500/35 bg-red-500/10 text-red-300",
  };
  return (
    <span className={cn("inline-flex items-center gap-1.5 rounded-md border px-2 py-1 text-[11px] font-medium", colors[variant], className)}>
      {children}
    </span>
  );
}

export function Switch({ checked, onCheckedChange, disabled }) {
  return (
    <SwitchPrimitive.Root
      checked={checked}
      onCheckedChange={onCheckedChange}
      disabled={disabled}
      className="relative h-6 w-11 rounded-full border border-slate-600/70 bg-slate-800 transition data-[state=checked]:border-blue-400/50 data-[state=checked]:bg-blue-500/80 disabled:opacity-45"
    >
      <SwitchPrimitive.Thumb className="block h-[18px] w-[18px] translate-x-[3px] rounded-full bg-slate-300 shadow transition-transform duration-200 data-[state=checked]:translate-x-[23px] data-[state=checked]:bg-white" />
    </SwitchPrimitive.Root>
  );
}

export function Tabs({ defaultValue, className, children }) {
  return <TabsPrimitive.Root defaultValue={defaultValue} className={className}>{children}</TabsPrimitive.Root>;
}

export function TabsList({ className, children }) {
  return (
    <TabsPrimitive.List className={cn("inline-flex rounded-lg border border-slate-700/50 bg-slate-950/35 p-1", className)}>
      {children}
    </TabsPrimitive.List>
  );
}

export function TabsTrigger({ value, children }) {
  return (
    <TabsPrimitive.Trigger
      value={value}
      className="rounded-md px-3 py-1.5 text-xs font-medium text-slate-400 transition data-[state=active]:bg-slate-700/70 data-[state=active]:text-white"
    >
      {children}
    </TabsPrimitive.Trigger>
  );
}

export function TabsContent({ value, children, className }) {
  return (
    <TabsPrimitive.Content value={value} className={cn("mt-3 focus:outline-none", className)}>
      {children}
    </TabsPrimitive.Content>
  );
}

export function Dialog({ open, onOpenChange, title, description, children, footer }) {
  return (
    <DialogPrimitive.Root open={open} onOpenChange={onOpenChange}>
      <DialogPrimitive.Portal>
        <DialogPrimitive.Overlay className="fixed inset-0 z-50 bg-slate-950/75 backdrop-blur-sm data-[state=open]:animate-[fadeIn_.2s_ease-out]" />
        <DialogPrimitive.Content className="fixed left-1/2 top-1/2 z-50 max-h-[88vh] w-[min(620px,calc(100vw-32px))] -translate-x-1/2 -translate-y-1/2 overflow-auto rounded-2xl border border-slate-600/65 bg-[#0b1727] p-6 text-slate-100 shadow-2xl">
          <div className="pr-8">
            <DialogPrimitive.Title className="text-lg font-semibold">{title}</DialogPrimitive.Title>
            {description ? <DialogPrimitive.Description className="mt-1 text-sm text-slate-400">{description}</DialogPrimitive.Description> : null}
          </div>
          <DialogPrimitive.Close className="absolute right-4 top-4 rounded-lg p-2 text-slate-500 transition hover:bg-slate-800 hover:text-white">
            <X className="h-4 w-4" />
          </DialogPrimitive.Close>
          <div className="mt-5">{children}</div>
          {footer ? <div className="mt-6 flex justify-end gap-2">{footer}</div> : null}
        </DialogPrimitive.Content>
      </DialogPrimitive.Portal>
    </DialogPrimitive.Root>
  );
}
