/**
 * TrustScore Component
 * Displays trust score for model predictions based on explainability and confidence.
 */

import React from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import { Shield, CheckCircle, AlertCircle, Info } from 'lucide-react';

interface TrustScoreProps {
  confidence: number;
  explainability: number;
  modelAccuracy: number;
  dataQuality: number;
}

export const TrustScore: React.FC<TrustScoreProps> = ({
  confidence,
  explainability,
  modelAccuracy,
  dataQuality
}) => {
  const calculateTrustScore = () => {
    // Weighted average of factors
    const weights = {
      confidence: 0.3,
      explainability: 0.25,
      modelAccuracy: 0.25,
      dataQuality: 0.2
    };
    
    const score = (
      confidence * weights.confidence +
      explainability * weights.explainability +
      modelAccuracy * weights.modelAccuracy +
      dataQuality * weights.dataQuality
    ) * 100;
    
    return Math.min(Math.max(score, 0), 100);
  };

  const trustScore = calculateTrustScore();
  
  const getTrustLevel = (score: number) => {
    if (score >= 80) return { level: 'High Trust', color: 'bg-green-500', icon: CheckCircle };
    if (score >= 60) return { level: 'Medium Trust', color: 'bg-yellow-500', icon: Shield };
    return { level: 'Low Trust', color: 'bg-red-500', icon: AlertCircle };
  };
  
  const trustInfo = getTrustLevel(trustScore);
  const TrustIcon = trustInfo.icon;

  const factors = [
    { name: 'Confidence', value: confidence * 100, weight: 30 },
    { name: 'Explainability', value: explainability * 100, weight: 25 },
    { name: 'Model Accuracy', value: modelAccuracy * 100, weight: 25 },
    { name: 'Data Quality', value: dataQuality * 100, weight: 20 }
  ];

  return (
    <Card>
      <CardHeader className="pb-3">
        <div className="flex justify-between items-center">
          <CardTitle className="text-sm font-medium">
            Trust Score
          </CardTitle>
          <Badge className={trustInfo.color}>
            {trustInfo.level}
          </Badge>
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="flex items-center gap-3 p-3 bg-muted rounded">
          <div className={`p-2 rounded ${trustInfo.color}`}>
            <TrustIcon className="h-6 w-6 text-white" />
          </div>
          <div>
            <div className="text-3xl font-bold">{trustScore.toFixed(1)}</div>
            <div className="text-xs text-muted-foreground">Overall Trust Score</div>
          </div>
        </div>

        <div className="space-y-3">
          <div className="text-xs font-medium text-muted-foreground">Trust Factors</div>
          {factors.map((factor, index) => (
            <div key={index} className="space-y-1">
              <div className="flex items-center justify-between text-sm">
                <div className="flex items-center gap-2">
                  <Info className="h-3 w-3 text-muted-foreground" />
                  <span className="text-muted-foreground">{factor.name}</span>
                </div>
                <span className="font-medium">{factor.value.toFixed(1)}%</span>
              </div>
              <Progress value={factor.value} className="h-2" />
            </div>
          ))}
        </div>

        <div className="pt-2 border-t">
          <div className="text-xs text-muted-foreground">
            Trust score is calculated as a weighted average of confidence, explainability, model accuracy, and data quality.
          </div>
        </div>
      </CardContent>
    </Card>
  );
};
