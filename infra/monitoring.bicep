// Azure Monitor signals for the six agents: application traces, control-plane logs and one alert per kind of work.
// The SRE Agent polls Azure Monitor alerts every minute, so no action group is needed.
targetScope = 'resourceGroup'

param location string = resourceGroup().location
param workspaceName string
param aksName string
@description('Leave empty when MySQL is not deployed.')
param mysqlName string = ''
@description('Application Insights of the SRE Agent, created by sre-agent.bicep. The workbook reads token use from it.')
param agentInsightsName string = 'appi-sre-aiops-demo'

var tags = { purpose: 'aiops-sre-agent-test' }

resource law 'Microsoft.OperationalInsights/workspaces@2023-09-01' existing = { name: workspaceName }
resource aks 'Microsoft.ContainerService/managedClusters@2024-09-01' existing = { name: aksName }
resource mysql 'Microsoft.DBforMySQL/flexibleServers@2023-12-30' existing = if (!empty(mysqlName)) { name: mysqlName }

resource shopInsights 'Microsoft.Insights/components@2020-02-02' = {
  name: 'appi-shop'
  location: location
  tags: tags
  kind: 'web'
  properties: { Application_Type: 'web', WorkspaceResourceId: law.id }
}

// AKSAuditAdmin answers "who changed this deployment and when".
resource aksLogs 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'to-log-analytics'
  scope: aks
  properties: {
    workspaceId: law.id
    logAnalyticsDestinationType: 'Dedicated'
    logs: [ { category: 'kube-audit-admin', enabled: true }, { category: 'guard', enabled: true } ]
  }
}

resource mysqlLogs 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = if (!empty(mysqlName)) {
  name: 'to-log-analytics'
  scope: mysql
  properties: {
    workspaceId: law.id
    logs: [ { category: 'MySqlSlowLogs', enabled: true }, { category: 'MySqlAuditLogs', enabled: true } ]
    metrics: [ { category: 'AllMetrics', enabled: true } ]
  }
}

// ---- sre-assistant: slower than the service level target, but not failing yet ----
resource latencyAlert 'Microsoft.Insights/scheduledQueryRules@2023-03-15-preview' = {
  name: 'shop-latency-high'
  location: location
  tags: tags
  properties: {
    severity: 3
    enabled: true
    evaluationFrequency: 'PT5M'
    windowSize: 'PT5M'
    scopes: [ shopInsights.id ]
    skipQueryValidation: true
    autoMitigate: true
    description: 'The p95 response time of the order service was above 500 ms in the last 5 minutes.'
    criteria: {
      allOf: [
        {
          query: 'requests | where cloud_RoleName == "order-api" | summarize P95 = percentile(duration, 95)'
          timeAggregation: 'Maximum'
          metricMeasureColumn: 'P95'
          operator: 'GreaterThan'
          threshold: 500
          failingPeriods: { numberOfEvaluationPeriods: 1, minFailingPeriodsToAlert: 1 }
        }
      ]
    }
  }
}

// ---- k8s-expert: node pressure from a platform metric ----
resource nodeAlert 'Microsoft.Insights/metricAlerts@2018-03-01' = {
  name: 'aks-node-memory-high'
  location: 'global'
  tags: tags
  properties: {
    severity: 2
    enabled: true
    evaluationFrequency: 'PT1M'
    windowSize: 'PT5M'
    scopes: [ aks.id ]
    autoMitigate: true
    description: 'The memory working set of a node was above 85% for 5 minutes.'
    criteria: {
      'odata.type': 'Microsoft.Azure.Monitor.SingleResourceMultipleMetricCriteria'
      allOf: [
        {
          name: 'memory'
          criterionType: 'StaticThresholdCriterion'
          metricNamespace: 'Microsoft.ContainerService/managedClusters'
          metricName: 'node_memory_working_set_percentage'
          operator: 'GreaterThan'
          threshold: 85
          timeAggregation: 'Average'
        }
      ]
    }
  }
}

// ---- change-manager: somebody changed the database or the cluster ----
resource changeAlert 'Microsoft.Insights/activityLogAlerts@2020-10-01' = {
  name: 'change-detected'
  location: 'global'
  tags: tags
  properties: {
    enabled: true
    scopes: [ resourceGroup().id ]
    description: 'The database server or the AKS cluster was changed.'
    condition: {
      allOf: [
        { field: 'category', equals: 'Administrative' }
        { field: 'status', equals: 'Succeeded' }
        {
          anyOf: [
            { field: 'operationName', equals: 'Microsoft.DBforMySQL/flexibleServers/write' }
            { field: 'operationName', equals: 'Microsoft.DBforMySQL/flexibleServers/delete' }
            { field: 'operationName', equals: 'Microsoft.ContainerService/managedClusters/write' }
          ]
        }
      ]
    }
    actions: { actionGroups: [] }
  }
}

// ---- csp-expert: a network rule or public address changed ----
resource networkAlert 'Microsoft.Insights/activityLogAlerts@2020-10-01' = {
  name: 'network-exposure-changed'
  location: 'global'
  tags: tags
  properties: {
    enabled: true
    scopes: [ resourceGroup().id ]
    description: 'A network security rule or a public IP address was changed.'
    condition: {
      allOf: [
        { field: 'category', equals: 'Administrative' }
        { field: 'status', equals: 'Succeeded' }
        {
          anyOf: [
            { field: 'operationName', equals: 'Microsoft.Network/networkSecurityGroups/write' }
            { field: 'operationName', equals: 'Microsoft.Network/networkSecurityGroups/securityRules/write' }
            { field: 'operationName', equals: 'Microsoft.Network/publicIPAddresses/write' }
          ]
        }
      ]
    }
    actions: { actionGroups: [] }
  }
}

// ---- incident-analyzer: Azure itself reports a problem with one of our resources ----
resource healthAlert 'Microsoft.Insights/activityLogAlerts@2020-10-01' = {
  name: 'azure-resource-health'
  location: 'global'
  tags: tags
  properties: {
    enabled: true
    scopes: [ resourceGroup().id ]
    description: 'Azure reported that a resource in this group is degraded or unavailable.'
    condition: {
      allOf: [
        { field: 'category', equals: 'ResourceHealth' }
        {
          anyOf: [
            { field: 'properties.currentHealthStatus', equals: 'Degraded' }
            { field: 'properties.currentHealthStatus', equals: 'Unavailable' }
          ]
        }
      ]
    }
    actions: { actionGroups: [] }
  }
}

// The same numbers for people: Azure portal > Monitor > Workbooks.
resource workbook 'Microsoft.Insights/workbooks@2023-06-01' = {
  name: guid(resourceGroup().id, 'aiops-overview')
  location: location
  tags: tags
  kind: 'shared'
  properties: {
    displayName: 'AIOps overview'
    category: 'workbook'
    sourceId: law.id
    serializedData: replace(replace(replace(loadTextContent('workbook.json'), '__AGENT_INSIGHTS__', resourceId('Microsoft.Insights/components', agentInsightsName)), '__INSIGHTS__', shopInsights.id), '__WORKSPACE__', law.id)
  }
}

output shopInsightsName string = shopInsights.name
