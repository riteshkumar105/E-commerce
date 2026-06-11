/**
 * ModelConfidence Component
 * Displays model confidence score with visual indicator.
 */

import React from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Progress } from '@/components/ui/progress';
import { Badge } from '@/components/ui/badge';
import { Shield, AlertTriangle, CheckCircle } from 'lucide-react';

interface ModelConfidenceProps {
  confidence: number;
  modelType: string;
  threshold?: number;
}

export const ModelConfidence: React.FC<ModelConfidenceProps> = ({ 
  confidence, 
  modelType,
  threshold = 0.7 
}) => {
  const confidencePercentage = Math.min(Math.max(confidence * 100, 0), 100);
  
  const getConfidenceLevel = (score: number) => {
    if (score >= 0.8) return { level: 'High', color: 'bg-green-500', icon: CheckCircle };
    if (score >= 0.6) return { level: 'Medium', color: 'bg-yellow-500', icon: Shield };
    return { level: 'Low', color: 'bg-red-500', icon: AlertTriangle };
  };
  
  const confidenceInfo = getConfidenceLevel(confidence);
  const ConfidenceIcon = confidenceInfo.icon;
  
  return (
    <Card>
      <CardHeader className="pb-3">
        <div className="flex justify-between items-center">
          <CardTitle className="text-sm font-medium">
            Model Confidence
          </CardTitle>
          <Badge className={confidenceInfo.color}>
            {confidenceInfo.level}
          </Badge>
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="flex items-center gap-3 p-3 bg-muted rounded">
          <div className={`p-2 rounded ${confidenceInfo.color}`}>
            <ConfidenceIcon className="h-5 w-5 text-white" />
          </div>
          <div>
            <div className="text-2xl font-bold">{confidencePercentage.toFixed(1)}%</div>
            <div className="text-xs text-muted-foreground">{modelType}</div>
          </div>
        </div>

        <div className="space-y-2">
          <div className="flex items-center justify-between text-sm">
            <span className="text-muted-foreground">Confidence Score</span>
            <span className="font-medium">{confidencePercentage.toFixed(1)}%</span>
          </div>
          <Progress value={confidencePercentage} className="h-2" />
          <div className="flex items-center justify-between text-xs text-muted-foreground">
            <span>0%</span>
            <span>Threshold: {(threshold * 100).toFixed(0)}%</span>
            <span>100%</span>
          </div>
        </div>

        {confidence < threshold && (
          <div className="p-3 bg-red-50 border border-red-200 rounded">
            <div className="flex items-start gap-2">
              <AlertTriangle className="h-4 w-4 text-red-600 mt-0.5" />
              <div className="text-xs text-red-700">
                Confidence below threshold. Consider manual review or additional data.
              </div>
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  );
};
