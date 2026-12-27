#include <cmath>
#include <tuple>

#include <BlockTypeSupports/SharedLibrarySupport/SharedLibraryBlockApi.h>

using BlockTypeSupports::SharedLibrarySupport::SignalValue;
using SampleTimePointer = std::shared_ptr<PySysLinkBase::SampleTime>;

namespace
{
    // The accelerations of the gravity and of the motor, that stops when the angle is over 1 rad
    std::tuple<double, double> Pendulum(SampleTimePointer, double, bool, double angle)
    {
        return {-9.81 * std::sin(angle), angle < 1.0 ? 8.0 : 0.0};
    }

    double ZeroCrossings(SampleTimePointer, double, double angle)
    {
        return angle - 1.0;
    }
}

extern "C" void computePendulum(
    const SampleTimePointer& sampleTime, double currentTime, bool isMinorStep, const std::vector<SignalValue>& inputs, std::vector<SignalValue>& outputs)
{
    BlockTypeSupports::SharedLibrarySupport::InvokeTypedFunction<&Pendulum>(sampleTime, currentTime, isMinorStep, inputs, outputs);
}

extern "C" void pendulumZeroCrossings(
    const SampleTimePointer& sampleTime, double currentTime, const std::vector<SignalValue>& inputs, std::vector<double>& values)
{
    BlockTypeSupports::SharedLibrarySupport::InvokeTypedZeroCrossings<&ZeroCrossings>(sampleTime, currentTime, inputs, values);
}
