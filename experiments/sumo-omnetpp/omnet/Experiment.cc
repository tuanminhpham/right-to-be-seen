// SPDX-License-Identifier: MPL-2.0
// The Right to Be Seen. Synthetic timing experiment with Veins 5.3.1.
#include <omnetpp.h>
#include "veins/base/modules/BaseMobility.h"
#include "veins/modules/messages/BaseFrame1609_4_m.h"
#include <algorithm>
#include <array>
#include <deque>
#include <fstream>
#include <iomanip>
#include <sstream>
#include <tuple>
#include <vector>

using namespace omnetpp;
using std::string;
using std::vector;
using veins::Coord;
using veins::BaseFrame1609_4;

static SimTime ms(int t) { return SimTime(t, SIMTIME_MS); }
static string folder(cModule* m) { return m->getSimulation()->getSystemModule()->par("folder").stdstringValue(); }

// Input has been shifted onto a positive Cartesian playground. Zero-order hold.
class TraceMotion : public veins::BaseMobility {
    vector<std::pair<int, Coord>> path;
    size_t i = 0;
    cMessage *tick = nullptr;
    void plan() {
        if (i+1 < path.size()) scheduleAt(ms(path[i+1].first), tick);
    }
public:
    ~TraceMotion() override { cancelAndDelete(tick); }
    void initialize(int stage) override {
        if (stage == 0) {
            int node = getParentModule()->getIndex();
            std::ifstream in(folder(this) + "/motion.dat");
            int t,n;
            double x,y,z;
            while (in >> t >> n >> x >> y >> z) if (node == n) path.emplace_back(t,Coord(x,y,z));
            if (path.empty() || path[0].first != 0) throw cRuntimeError("Missing initial position for node %d",node);
            setStartPosition(path[0].second);
            tick = new cMessage("motion");
            tick->setSchedulingPriority(-20);
        }
        BaseMobility::initialize(stage);
        if (stage == 1) plan();
    }
    void handleSelfMsg(cMessage *msg) override {
        if (msg != tick) throw cRuntimeError("Unexpected movement event");
        move.setStart(path.at(++i).second);
        updatePosition();
        plan();
    }
};
Define_Module(TraceMotion);

// Local track indices 0, 1, 2. Neither selection rule receives any beacon,
// future conflict time, queue, receiver, or radio state.
struct Selector {
    int cursor = 0;
    std::array<int,3> first{{-1,-1,-1}}, last{{-1,-1,-1}};
    int choose(int slot, const std::array<int,3>& visible, const string& order, bool oldest) {
        int k = -1, next = -1;
        auto rank = [&](int a) { return std::make_pair(last[a] >= 0, last[a] < 0 ? first[a] : last[a]); };
        for (int offset=0; offset<3; ++offset) {
            int j = (cursor + offset)%3;
            int a = order.at(j)-'0';
            if (!visible.at(a)) continue;
            if (first[a] < 0) first[a] = slot;
            if (k == -1 || (oldest && rank(a) < rank(k))) { k = a; next = (j+1)%3; }
        }
        if (k != -1) { last[k]=slot; cursor=next; }
        return k;
    }
};

struct Slot { int t, local; std::array<int,3> ready; int beacon; };
struct Job { int obj, sample; };

class RtbsApp : public cSimpleModule, public cListener {
    int node = -1;
    string scenario, policy, arm, order;
    std::ofstream out;
    vector<Slot> slots;
    Selector selector;
    std::deque<Job> fifo;
    cMessage *tick = nullptr;
    bool busy = false;
    simtime_t lastChange = SIMTIME_ZERO, occupied = SIMTIME_ZERO;
    simsignal_t busySignal;
    cModule *mac = nullptr;
    int slot = 0;
    void row(const char* event, int obj, simtime_t sample, simtime_t now) {
        out << event << ',' << obj << ',' << (sample-ms(5000)).dbl()*1000 << ',' << (now-ms(5000)).dbl()*1000 << '\n';
    }
    void account() {
        auto now = std::min(simTime(),ms(5000));
        if (busy) occupied += now - lastChange;
        lastChange = now;
    }
    void receiveSignal(cComponent*, simsignal_t id, bool val, cObject*) override {
        if (id == busySignal) { account(); busy = val; }
    }
    void emitFrame(int obj, int sample, int bytes) {
        auto *frame = new BaseFrame1609_4("report");
        frame->setChannelNumber(178);
        frame->setUserPriority(3);
        frame->setRecipientAddress(-1);
        frame->setByteLength(bytes);
        // Experiment-only metadata in PSID and timestamp. Not an ETSI message.
        frame->setPsid(obj);
        frame->setTimestamp(ms(sample));
        send(frame,"lowerLayerOut");
    }
    void complete(int t) {
        if (fifo.empty()) return;
        int start = t-100;
        bool early = scenario=="early_control";
        int offset = start - (early ? 600 : 2800);
        if ((early || scenario=="edge_busy" || scenario=="both") && offset>=0 && offset<1200 && offset%200==0) return;
        auto job = fifo.front(); fifo.pop_front();
        int from = early ? 500 : 2700;
        bool shifted = scenario.rfind("shift_",0)==0;
        if (shifted) from += std::stoi(scenario.substr(6));
        bool outage = (early || shifted || scenario=="link_loss" || scenario=="both") && t>=from && t<from+700;
        row(outage ? "road_block" : "road_submit", job.obj, ms(job.sample), simTime());
        if (!outage) emitFrame(job.obj,job.sample,300);
    }
    void processSlot() {
        int t = 100 * slot;
        if (node==1 && slot>0) complete(t);
        if (slot>=50) return;
        const auto& obs = slots.at(slot);
        if (node==0 && obs.local) row("local",0,ms(t),ms(t+50));
        if (node==1) {
            int k = selector.choose(slot,obs.ready,order,policy=="oldest");
            if (k>=0) {
                fifo.push_back({k,t});
                row("select",k,ms(t),simTime());
            }
        }
        if (node==2 && arm=="on" && obs.beacon) {
            emitFrame(3,t,200);
            row("beacon_submit",0,ms(t),simTime());
        }
        ++slot;
        if (slot<50 || node==1) scheduleAt(simTime()+ms(100),tick);
    }
public:
    ~RtbsApp() override { cancelAndDelete(tick); }
    void initialize() override {
        auto root = getSimulation()->getSystemModule();
        node = getParentModule()->getIndex();
        scenario = root->par("scenario").stdstringValue();
        policy = root->par("policy").stdstringValue();
        arm = root->par("arm").stdstringValue();
        order = root->par("order").stdstringValue();
        tick = new cMessage("sample");
        if (node >= 3) {
            if (scenario != "congested") return;
            std::ifstream input(folder(this)+"/phases.dat");
            int us = -1;
            for(int k=3;k<=node;++k) if (!(input>>us)) throw cRuntimeError("No background phase");
            scheduleAt(SimTime(us,SIMTIME_US),tick);
            return;
        }
        std::ifstream input(folder(this)+"/observations.csv");
        string line;
        std::getline(input,line);
        while (std::getline(input,line)) {
            std::replace(line.begin(),line.end(),',',' ');
            std::istringstream stream(line);
            Slot r;
            if (!(stream>>r.t>>r.local>>r.ready[0]>>r.ready[1]>>r.ready[2]>>r.beacon)
                    || r.t != -5000+100*int(slots.size())) throw cRuntimeError("Invalid observation");
            slots.push_back(r);
        }
        if (slots.size()!=50) throw cRuntimeError("Expected 50 samples");
        out.open(folder(this)+"/"+scenario+"_"+policy+"_"+arm+"_"+std::to_string(node)+".csv");
        if (!out) throw cRuntimeError("Cannot open log file");
        out << "event,obj,sample_ms,event_ms\n" << std::fixed << std::setprecision(9);
        mac = getParentModule()->getSubmodule("nic")->getSubmodule("mac1609_4");
        busySignal = registerSignal("org_car2x_veins_modules_mac_sigChannelBusy");
        mac->subscribe(busySignal,this);
        // Beacon generation includes 50 ms before radio hand-off.
        scheduleAt(ms(node==2 ? 50 : 0),tick);
    }
    void handleMessage(cMessage* msg) override {
        if (msg==tick) {
            if (node<3) processSlot();
            else {
                emitFrame(4,0,1000);
                if (simTime()+ms(20)<ms(5000)) scheduleAt(simTime()+ms(20),tick);
            }
            return;
        }
        if (node==0 && msg->arrivedOn("lowerLayerIn")) {
            auto frame = check_and_cast<BaseFrame1609_4*>(msg);
            int obj=frame->getPsid();
            if (obj<4) row(obj==3 ? "beacon_rx" : "road_rx",obj==3 ? 0 : obj,frame->getTimestamp(),simTime());
        }
        delete msg;
    }
    void finish() override {
        if (node<3) {
            account();
            mac->unsubscribe(busySignal,this);
            out << "cbr," << node << ",0," << occupied.dbl()/5.0 << '\n';
            out.close();
        }
    }
};
Define_Module(RtbsApp);
