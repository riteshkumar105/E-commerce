/**
 * ExplainCard Component
 * Displays model explanation with textual and visual representation.
 */

import React from 'react';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Info, ChevronDown, ChevronUp } from 'lucide-react';

interface ExplainCardProps {
  explanation: {
    model_type: string;
    method: string;
    predicted_class?: string;
    predicted_value?: number;
    score?: number;
    textual_explanation: string;
    top_features: Array<{
      feature: string;
      weight?: number;
      shap_value?: number;
      contribution?: string;
    }>;
  };
  expanded?: boolean;
  onToggle?: () => void;
}

export const ExplainCard: React.FC<ExplainCardProps> = ({ explanation, expanded = false, onToggle }) => {
  const formatValue = (value: number) => {
    return value.toFixed(3);
  };

  const getMethodColor = (method: string) => {
    switch (method) {
      case 'shap': return 'bg-blue-500';
      case 'lime': return 'bg-green-500';
      default: return 'bg-gray-500';
    }
  };

  return (
    <Card>
      <CardHeader className="pb-3">
        <div className="flex justify-between items-start">
          <div>
            <CardTitle className="text-sm font-medium">
              Model Explanation
            </CardTitle>
            <CardDescription className="text-xs mt-1">
              {explanation.model_type.replace('_', ' ').toUpperCase()}
            </CardDescription>
          </div>
          <div className="flex items-center gap-2">
            <Badge className={getMethodColor(explanation.method)}>
              {explanation.method.toUpperCase()}
            </Badge>
            <Button variant="ghost" size="sm" onClick={onToggle}>
              {expanded ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
            </Button>
          </div>
        </div>
      </CardHeader>
      <CardContent className="space-y-3">
        {/* Prediction Result */}
        <div className="flex items-center justify-between p-3 bg-muted rounded">
          <div className="flex items-center gap-2">
            <Info className="h-4 w-4 text-muted-foreground" />
            <span className="text-sm text-muted-foreground">Prediction</span>
          </div>
          <span className="font-semibold">
            {explanation.predicted_class || explanation.predicted_value?.toFixed(2) || 'N/A'}
          </span>
        </div>

        {/* Confidence Score */}
        {explanation.score !== undefined && (
          <div className="flex items-center justify-between text-sm">
            <span className="text-muted-foreground">Confidence</span>
            <span className="font-medium">{(explanation.score * 100).toFixed(1)}%</span>
          </div>
        )}

        {/* Top Features */}
        {expanded && (
          <div className="space-y-2 pt-2 border-t">
            <div className="text-xs font-medium text-muted-foreground">Top Contributing Features</div>
            {explanation.top_features.slice(0, 5).map((feature, index) => (
              <div key={index} className="flex items-center justify-between text-sm p-2 bg-muted/50 rounded">
                <span className="flex-1">{feature.feature}</span>
                <span className={`font-medium ${
                  (feature.weight || feature.shap_value || 0) > 0 ? 'text-green-600' : 'text-red-600'
                }`}>
                  {formatValue(feature.weight || feature.shap_value || 0)}
                </span>
              </div>
            ))}
          </div>
        )}

        {/* Textual Explanation */}
        {expanded && explanation.textual_explanation && (
          <div className="pt-2 border-t">
            <div className="text-xs font-medium text-muted-foreground mb-2">Explanation</div>
            <div className="text-xs text-muted-foreground whitespace-pre-line">
              {explanation.textual_explanation}
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  );
};
