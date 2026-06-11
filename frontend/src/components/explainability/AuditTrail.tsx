/**
 * AuditTrail Component
 * Displays audit trail of model explanations and predictions.
 */

import React from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Clock, User, FileText } from 'lucide-react';

interface AuditTrailProps {
  auditLog: Array<{
    timestamp: string;
    model_type: string;
    method: string;
    instance_id: string;
    user?: string;
    action: string;
  }>;
  maxEntries?: number;
}

export const AuditTrail: React.FC<AuditTrailProps> = ({ auditLog, maxEntries = 10 }) => {
  const formatTimestamp = (timestamp: string) => {
    const date = new Date(timestamp);
    return date.toLocaleString();
  };

  const getActionColor = (action: string) => {
    switch (action) {
      case 'prediction': return 'bg-blue-500';
      case 'explanation': return 'bg-green-500';
      case 'training': return 'bg-purple-500';
      default: return 'bg-gray-500';
    }
  };

  const displayedLogs = auditLog.slice(0, maxEntries);

  return (
    <Card>
      <CardHeader className="pb-3">
        <div className="flex justify-between items-center">
          <CardTitle className="text-sm font-medium">
            Audit Trail
          </CardTitle>
          <Badge variant="secondary">
            {auditLog.length} entries
          </Badge>
        </div>
      </CardHeader>
      <CardContent className="space-y-3">
        {displayedLogs.length === 0 ? (
          <div className="text-center py-4 text-muted-foreground text-sm">
            No audit entries available
          </div>
        ) : (
          displayedLogs.map((log, index) => (
            <div key={index} className="flex items-start gap-3 p-3 bg-muted rounded hover:bg-muted/80 transition-colors">
              <div className="flex-shrink-0">
                <Clock className="h-4 w-4 text-muted-foreground mt-0.5" />
              </div>
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 mb-1">
                  <Badge className={getActionColor(log.action)} variant="secondary">
                    {log.action}
                  </Badge>
                  <span className="text-xs text-muted-foreground">
                    {log.model_type.replace('_', ' ')}
                  </span>
                </div>
                <div className="text-sm font-medium truncate">
                  Instance: {log.instance_id}
                </div>
                <div className="flex items-center gap-2 mt-1">
                  <span className="text-xs text-muted-foreground">
                    {formatTimestamp(log.timestamp)}
                  </span>
                  {log.user && (
                    <span className="text-xs text-muted-foreground">
                      • {log.user}
                    </span>
                  )}
                </div>
              </div>
            </div>
          ))
        )}

        {auditLog.length > maxEntries && (
          <div className="text-center pt-2">
            <span className="text-xs text-muted-foreground">
              Showing {maxEntries} of {auditLog.length} entries
            </span>
          </div>
        )}
      </CardContent>
    </Card>
  );
};
