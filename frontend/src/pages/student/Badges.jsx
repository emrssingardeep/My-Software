import React from 'react'
import { useQuery } from '@tanstack/react-query'
import {
  Box,
  Flex,
  Heading,
  HStack,
  Icon,
  SimpleGrid,
  Text,
  VStack,
} from '@chakra-ui/react'
import { Headphones, BookOpen, PenTool, Mic } from 'lucide-react'
import api from '../../lib/api.js'
import PageShell, { Loading, ErrorAlert } from '../../components/PageShell.jsx'
import XPBar from '../../components/XPBar.jsx'
import StreakDisplay from '../../components/StreakDisplay.jsx'
import { SKILL_SCHEMES } from '../../theme.js'

const MODULE_ICONS = {
  listening: Headphones,
  reading: BookOpen,
  writing: PenTool,
  speaking: Mic,
}

export default function Badges() {
  const modulesQ = useQuery({
    queryKey: ['modules'],
    queryFn: async () => (await api.get('/modules')).data,
  })

  const modules = Array.isArray(modulesQ.data) ? modulesQ.data : []

  return (
    <PageShell
      help={{
        title: 'Progress and milestones',
        text:
          'Track your XP and streak across the four modules. Earn XP by submitting exercises, and keep a streak alive by practicing every day.',
        examples: [
          'Each submission earns XP based on your score.',
          'Streaks reset if you skip a day. Avoid breaking your streak!',
        ],
      }}
    >
      <PageShell.Header
        title="Progress"
        subtitle="Your XP and streaks across the four skill modules."
      />

      {modulesQ.isLoading ? (
        <Loading />
      ) : modulesQ.error ? (
        <ErrorAlert error={modulesQ.error} title="Could not load progress" />
      ) : modules.length === 0 ? (
        <Box bg="white" p={6} rounded="lg" borderWidth="1px" borderColor="gray.200">
          <Text fontSize="sm" color="gray.500">
            No modules found.
          </Text>
        </Box>
      ) : (
        <SimpleGrid columns={{ base: 1, md: 2 }} spacing={4}>
          {modules.map((m) => {
            const type = m.module_type
            const scheme = SKILL_SCHEMES[type] || 'blue'
            const IconComp = MODULE_ICONS[type] || BookOpen
            const progress = m.progress || {}
            const xp = progress.xp ?? progress.points ?? 0
            const streak = progress.streak_days ?? 0
            return (
              <Box
                key={m.id || type}
                bg="white"
                borderWidth="1px"
                borderColor="gray.200"
                rounded="lg"
                p={5}
              >
                <HStack spacing={3} mb={4}>
                  <Flex
                    w={12}
                    h={12}
                    rounded="md"
                    bg={`${scheme}.100`}
                    color={`${scheme}.600`}
                    align="center"
                    justify="center"
                  >
                    <Icon as={IconComp} boxSize={6} />
                  </Flex>
                  <Box>
                    <Heading size="sm">{m.title || type}</Heading>
                    <Text fontSize="xs" color="gray.500" textTransform="capitalize">
                      {type}
                    </Text>
                  </Box>
                </HStack>
                <VStack align="stretch" spacing={4}>
                  <XPBar xp={xp} colorScheme={scheme} />
                  <Flex justify="space-between" align="center">
                    <StreakDisplay days={streak} />
                    <Text fontSize="xs" color="gray.500">
                      {progress.submissions_count != null
                        ? `${progress.submissions_count} submissions`
                        : ''}
                    </Text>
                  </Flex>
                </VStack>
              </Box>
            )
          })}
        </SimpleGrid>
      )}
    </PageShell>
  )
}
