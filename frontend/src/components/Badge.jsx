import React from 'react'
import { Box, Flex, Icon, Text, VStack } from '@chakra-ui/react'
import {
  Award,
  Star,
  Trophy,
  Flame,
  Headphones,
  BookOpen,
  PenTool,
  Mic,
  Medal,
  Rocket,
  Crown,
  Sparkles,
  Target,
  Zap,
  GraduationCap,
  Lock,
} from 'lucide-react'

const ICONS = {
  award: Award,
  star: Star,
  trophy: Trophy,
  flame: Flame,
  headphones: Headphones,
  'book-open': BookOpen,
  'pen-tool': PenTool,
  mic: Mic,
  medal: Medal,
  rocket: Rocket,
  crown: Crown,
  sparkles: Sparkles,
  target: Target,
  zap: Zap,
  'graduation-cap': GraduationCap,
}

export default function BadgeTile({ code, name, icon, earned = true, description, size = 'md' }) {
  const IconComp = (icon && ICONS[icon]) || Award
  const iconSize = size === 'lg' ? 10 : size === 'sm' ? 5 : 7
  const wrapperSize = size === 'lg' ? 24 : size === 'sm' ? 14 : 20

  return (
    <VStack spacing={2} opacity={earned ? 1 : 0.4} filter={earned ? 'none' : 'grayscale(100%)'}>
      <Flex
        align="center"
        justify="center"
        rounded="full"
        w={wrapperSize}
        h={wrapperSize}
        bgGradient={earned ? 'linear(to-br, yellow.300, orange.400, orange.500)' : undefined}
        bg={earned ? undefined : 'gray.200'}
        color={earned ? 'white' : 'gray.500'}
        shadow={earned ? 'md' : 'none'}
        borderWidth={earned ? 0 : '1px'}
        borderColor="gray.300"
      >
        <Icon as={earned ? IconComp : Lock} boxSize={iconSize} />
      </Flex>
      <Text fontSize="sm" fontWeight="medium">
        {name || code}
      </Text>
      {description ? (
        <Text fontSize="xs" color="gray.500" textAlign="center">
          {description}
        </Text>
      ) : null}
    </VStack>
  )
}
