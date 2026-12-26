// AIOps test workload: AKS app, MySQL, Log Analytics, alerts. All names and data are synthetic.
targetScope = 'resourceGroup'

param location string = resourceGroup().location
param nodeSize string = 'Standard_D2s_v5'
param mysqlSku string = 'Standard_B1ms'
param mysqlAdmin string = 'aiopsadmin'
@secure()
param mysqlPassword string
@description('Set to false when MySQL is not available in the subscription or region.')
param deployMySql bool = true

var suffix = take(uniqueString(resourceGroup().id), 6)
var tags = { purpose: 'aiops-sre-agent-test' }

resource law 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: 'law-aiops-${suffix}'
  location: location
  tags: tags
  properties: { sku: { name: 'PerGB2018' }, retentionInDays: 30, workspaceCapping: { dailyQuotaGb: 2 } }
}

resource aks 'Microsoft.ContainerService/managedClusters@2024-09-01' = {
  name: 'aks-aiops-${suffix}'
  location: location
  tags: tags
  sku: { name: 'Base', tier: 'Free' }
  identity: { type: 'SystemAssigned' }
  properties: {
    dnsPrefix: 'aiops-${suffix}'
    aadProfile: { managed: true, enableAzureRBAC: true }
    disableLocalAccounts: true
    agentPoolProfiles: [
      { name: 'system', count: 1, vmSize: nodeSize, osType: 'Linux', mode: 'System' }
    ]
    addonProfiles: {
      omsagent: { enabled: true, config: { logAnalyticsWorkspaceResourceID: law.id, useAADAuth: 'true' } }
    }
  }
}

resource dcr 'Microsoft.Insights/dataCollectionRules@2022-06-01' = {
  name: 'MSCI-${location}-aks-aiops-${suffix}'
  location: location
  tags: tags
  kind: 'Linux'
  properties: {
    dataSources: {
      extensions: [
        {
          name: 'ContainerInsightsExtension'
          extensionName: 'ContainerInsights'
          streams: [ 'Microsoft-ContainerLogV2', 'Microsoft-KubeEvents', 'Microsoft-KubePodInventory', 'Microsoft-Perf', 'Microsoft-InsightsMetrics' ]
          extensionSettings: {
            dataCollectionSettings: { interval: '1m', namespaceFilteringMode: 'Off', enableContainerLogV2: true }
          }
        }
      ]
    }
    destinations: { logAnalytics: [ { name: 'law', workspaceResourceId: law.id } ] }
    dataFlows: [
      {
        streams: [ 'Microsoft-ContainerLogV2', 'Microsoft-KubeEvents', 'Microsoft-KubePodInventory', 'Microsoft-Perf', 'Microsoft-InsightsMetrics' ]
        destinations: [ 'law' ]
      }
    ]
  }
}

resource dcra 'Microsoft.Insights/dataCollectionRuleAssociations@2022-06-01' = {
  name: 'ContainerInsightsExtension'
  scope: aks
  properties: { dataCollectionRuleId: dcr.id }
}

resource mysql 'Microsoft.DBforMySQL/flexibleServers@2023-12-30' = if (deployMySql) {
  name: 'mysql-aiops-${suffix}'
  location: location
  tags: tags
  sku: { name: mysqlSku, tier: 'Burstable' }
  properties: {
    version: '8.0.21'
    administratorLogin: mysqlAdmin
    administratorLoginPassword: mysqlPassword
    storage: { storageSizeGB: 20 }
    backup: { backupRetentionDays: 7, geoRedundantBackup: 'Disabled' }
    highAvailability: { mode: 'Disabled' }
    network: { publicNetworkAccess: 'Disabled' }
  }
}

// Planted findings for the CSP Expert test. The NSG is attached to nothing, so it exposes nothing.
resource nsg 'Microsoft.Network/networkSecurityGroups@2024-01-01' = {
  name: 'nsg-aiops-legacy-${suffix}'
  location: location
  tags: tags
  properties: {
    securityRules: [
      {
        name: 'allow-ssh-any'
        properties: {
          priority: 100, direction: 'Inbound', access: 'Allow', protocol: 'Tcp'
          sourceAddressPrefix: '*', sourcePortRange: '*', destinationAddressPrefix: '*', destinationPortRange: '22'
        }
      }
    ]
  }
}

resource idleDisk 'Microsoft.Compute/disks@2024-03-02' = {
  name: 'disk-aiops-unattached-${suffix}'
  location: location
  tags: tags
  sku: { name: 'Standard_LRS' }
  properties: { creationData: { createOption: 'Empty' }, diskSizeGB: 32 }
}

resource alert 'Microsoft.Insights/scheduledQueryRules@2023-03-15-preview' = {
  name: 'order-api-http-5xx'
  location: location
  tags: tags
  properties: {
    severity: 1
    enabled: true
    evaluationFrequency: 'PT5M'
    windowSize: 'PT5M'
    scopes: [ law.id ]
    skipQueryValidation: true
    autoMitigate: true
    description: 'order-api returned more than 20 HTTP 5xx responses in the last 5 minutes.'
    criteria: {
      allOf: [
        {
          query: 'ContainerLogV2 | where PodNamespace == "shop" and ContainerName == "order-api" | extend m = parse_json(tostring(LogMessage)) | where toint(m.status) >= 500 | summarize ErrorCount = count()'
          timeAggregation: 'Total'
          metricMeasureColumn: 'ErrorCount'
          operator: 'GreaterThan'
          threshold: 20
          failingPeriods: { numberOfEvaluationPeriods: 1, minFailingPeriodsToAlert: 1 }
        }
      ]
    }
  }
}

output workspaceId string = law.id
output workspaceCustomerId string = law.properties.customerId
output aksName string = aks.name
output aksId string = aks.id
output mysqlName string = deployMySql ? mysql.name : ''
