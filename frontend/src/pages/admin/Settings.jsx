import React, { useEffect, useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  Alert,
  AlertDescription,
  AlertIcon,
  AlertTitle,
  Badge,
  Box,
  Button,
  Flex,
  FormControl,
  FormHelperText,
  FormLabel,
  Heading,
  HStack,
  Icon,
  Select,
  SimpleGrid,
  Stat,
  StatLabel,
  StatNumber,
  Table,
  Tbody,
  Td,
  Text,
  Th,
  Thead,
  Tr,
  useToast,
  VStack,
} from '@chakra-ui/react'
import { Save, Cpu, Activity } from 'lucide-react'
import api, { extractErrorMessage } from '../../lib/api.js'
import PageShell, { Loading, ErrorAlert } from '../../components/PageShell.jsx'

const MODES = [
  {
    value: 'rules',
    label: 'Rules only',
    description:
      'Deterministic scoring using the built-in rule engine. No external calls.',
  },
  {
    value: 'online',
    label: 'Online AI',
    description: 'Scores with a cloud LLM provider. Requires an API key.',
  },
  {
    value: 'offline',
    label: 'Offline AI',
    description: 'Scores with a self-hosted LLM (e.g. Ollama). No external calls.',
  },
  {
    value: 'hybrid',
    label: 'Hybrid (rules + AI)',
    description:
      'Rules first; falls back to the AI model for open-ended tasks.',
  },
]

const MODES_NEEDING_KEY = new Set(['online', 'hybrid'])

export default function AdminSettings() {
  const qc = useQueryClient()
  const toast = useToast()

  const aiModeQ = useQuery({
    queryKey: ['admin-ai-mode'],
    queryFn: async () => (await api.get('/admin/ai-mode')).data,
  })

  const usageQ = useQuery({
    queryKey: ['admin-ai-usage', 7],
    queryFn: async () =>
      (await api.get('/admin/ai-usage', { params: { days: 7 } })).data,
  })

  const [mode, setMode] = useState(null)
  useEffect(() => {
    if (aiModeQ.data?.mode && mode === null) setMode(aiModeQ.data.mode)
  }, [aiModeQ.data, mode])

  const saveM = useMutation({
    mutationFn: async (newMode) =>
      (await api.post('/admin/ai-mode', { mode: newMode })).data,
    onSuccess: (newData) => {
      qc.invalidateQueries({ queryKey: ['admin-ai-mode'] })
      toast({ title: 'Settings saved', status: 'success', duration: 2500 })
    },
    onError: (err) => {
      toast({
        title: 'Could not save settings',
        description: extractErrorMessage(err),
        status: 'error',
      })
    },
  })

  const hasApiKey = aiModeQ.data?.has_api_key !== false
  const warnMissingKey = mode && MODES_NEEDING_KEY.has(mode) && !hasApiKey
  const currentMode = aiModeQ.data?.mode
  const currentDesc = MODES.find((m) => m.value === (mode || currentMode))?.description

  const usageItems = Array.isArray(usageQ.data?.items)
    ? usageQ.data.items
    : Array.isArray(usageQ.data)
    ? usageQ.data
    : []

  // Simple bar chart (using divs)
  const maxCount = usageItems.reduce(
    (m, d) => Math.max(m, d.count ?? d.total ?? d.requests ?? 0),
    0
  )

  return (
    <PageShell
      help={{
        title: 'Settings',
        text:
          'Choose how submissions are graded. Rules mode is deterministic. Online calls an external LLM. Offline uses a self-hosted model. Hybrid combines both.',
        definition: {
          term: 'Provenance',
          body:
            'Every graded submission records which engine (rules or AI) produced the score so teachers can audit.',
        },
      }}
    >
      <PageShell.Header title="Settings" subtitle="Configure the grading engine." />

      {aiModeQ.isLoading ? (
        <Loading />
      ) : aiModeQ.error ? (
        <ErrorAlert error={aiModeQ.error} title="Could not load AI mode" />
      ) : (
        <>
          <Box bg="white" borderWidth="1px" borderColor="gray.200" rounded="lg" p={5}>
            <HStack spacing={3}>
              <Flex
                w={10}
                h={10}
                rounded="md"
                bg="blue.500"
                color="white"
                align="center"
                justify="center"
              >
                <Icon as={Cpu} boxSize={5} />
              </Flex>
              <Stat>
                <StatLabel color="gray.500" fontSize="xs">
                  Current AI mode
                </StatLabel>
                <StatNumber textTransform="capitalize">{currentMode || '-'}</StatNumber>
              </Stat>
              <Box>
                <Badge colorScheme={hasApiKey ? 'green' : 'orange'}>
                  {hasApiKey ? 'API key present' : 'No API key'}
                </Badge>
              </Box>
            </HStack>
          </Box>

          <Box bg="white" borderWidth="1px" borderColor="gray.200" rounded="lg" p={5} maxW="2xl">
            <VStack align="stretch" spacing={4}>
              <FormControl>
                <FormLabel>AI mode</FormLabel>
                <Select
                  value={mode || currentMode || 'rules'}
                  onChange={(e) => setMode(e.target.value)}
                >
                  {MODES.map((m) => (
                    <option key={m.value} value={m.value}>
                      {m.label}
                    </option>
                  ))}
                </Select>
                <FormHelperText>{currentDesc}</FormHelperText>
              </FormControl>

              {warnMissingKey ? (
                <Alert status="warning" rounded="md">
                  <AlertIcon />
                  <Box>
                    <AlertTitle>No AI API key is configured.</AlertTitle>
                    <AlertDescription fontSize="sm">
                      Switching to <strong>{mode}</strong> without a key will cause
                      submissions to fall back to rules-based scoring.
                    </AlertDescription>
                  </Box>
                </Alert>
              ) : null}

              {saveM.error ? <ErrorAlert error={extractErrorMessage(saveM.error)} /> : null}

              <HStack>
                <Button
                  colorScheme="blue"
                  leftIcon={<Icon as={Save} boxSize={4} />}
                  isLoading={saveM.isPending}
                  isDisabled={!mode || mode === currentMode}
                  onClick={() => saveM.mutate(mode)}
                >
                  Save
                </Button>
              </HStack>
            </VStack>
          </Box>

          <Box bg="white" borderWidth="1px" borderColor="gray.200" rounded="lg" p={5}>
            <HStack mb={3}>
              <Icon as={Activity} color="purple.500" />
              <Heading size="sm">AI usage (last 7 days)</Heading>
            </HStack>
            {usageQ.isLoading ? (
              <Loading />
            ) : usageQ.error ? (
              <ErrorAlert error={usageQ.error} title="Could not load AI usage" />
            ) : usageItems.length === 0 ? (
              <Text fontSize="sm" color="gray.500">
                No usage data in the past week.
              </Text>
            ) : (
              <>
                <SimpleGrid columns={{ base: 7 }} spacing={2} mb={3}>
                  {usageItems.slice(-7).map((d, i) => {
                    const count = d.count ?? d.total ?? d.requests ?? 0
                    const pct = maxCount ? (count / maxCount) * 100 : 0
                    return (
                      <VStack key={d.date || i} spacing={1}>
                        <Box
                          w="100%"
                          h={24}
                          bg="gray.100"
                          position="relative"
                          rounded="md"
                          overflow="hidden"
                        >
                          <Box
                            position="absolute"
                            bottom={0}
                            left={0}
                            right={0}
                            h={`${pct}%`}
                            bg="purple.400"
                            transition="height 0.3s"
                          />
                        </Box>
                        <Text fontSize="2xs" color="gray.500">
                          {d.date
                            ? new Date(d.date).toLocaleDateString(undefined, {
                                month: 'short',
                                day: 'numeric',
                              })
                            : `Day ${i + 1}`}
                        </Text>
                        <Text fontSize="xs" fontWeight="semibold">
                          {count}
                        </Text>
                      </VStack>
                    )
                  })}
                </SimpleGrid>
                <Table size="sm" variant="simple">
                  <Thead>
                    <Tr>
                      <Th>Date</Th>
                      <Th isNumeric>Requests</Th>
                      <Th isNumeric>Tokens</Th>
                      <Th isNumeric>Errors</Th>
                    </Tr>
                  </Thead>
                  <Tbody>
                    {usageItems.map((d, i) => (
                      <Tr key={d.date || i}>
                        <Td fontSize="xs">
                          {d.date ? new Date(d.date).toLocaleDateString() : `Day ${i + 1}`}
                        </Td>
                        <Td isNumeric fontSize="xs">
                          {d.count ?? d.total ?? d.requests ?? 0}
                        </Td>
                        <Td isNumeric fontSize="xs">
                          {d.tokens ?? '-'}
                        </Td>
                        <Td isNumeric fontSize="xs">
                          {d.errors ?? 0}
                        </Td>
                      </Tr>
                    ))}
                  </Tbody>
                </Table>
              </>
            )}
          </Box>
        </>
      )}
    </PageShell>
  )
}
