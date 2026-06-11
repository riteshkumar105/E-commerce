/**
 * Empty State Component
 * Displayed when there is no data to show.
 */

import React from 'react';
import clsx from 'clsx';
import { twMerge } from 'tailwind-merge';
import { Inbox } from 'lucide-react';

function cn(...inputs: (string | undefined)[]) {
  return twMerge(clsx(inputs));
}

interface EmptyStateProps extends React.HTMLAttributes<HTMLDivElement> {
  icon?: React.ReactNode;
  title?: string;
  description?: string;
  action?: React.ReactNode;
}

export const EmptyState: React.FC<EmptyStateProps> = ({
  icon = <Inbox className="h-12 w-12 text-slate-400" />,
  title = 'No data found',
  description = 'There is no data to display at this time.',
  action,
  className,
  ...props
}) => {
  return (
    <div
      className={cn(
        'flex flex-col items-center justify-center p-8 text-center',
        className
      )}
      {...props}
    >
      <div className="mb-4 text-slate-400 dark:text-slate-500">{icon}</div>
      <h3 className="text-lg font-semibold text-slate-900 dark:text-white mb-2">
        {title}
      </h3>
      <p className="text-sm text-slate-500 dark:text-slate-400 max-w-sm mb-4">
        {description}
      </p>
      {action}
    </div>
  );
};
